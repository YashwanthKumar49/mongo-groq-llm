
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import FastAPI, File, HTTPException, UploadFile, Depends
from fastapi.responses import FileResponse
from pymongo import MongoClient

from vision import describe_image
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, EmailStr, Field
from pymongo.errors import DuplicateKeyError

from auth import (
    users_collection,
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)





# --------------------------------------------------
# 1. Application configuration
# --------------------------------------------------

app = FastAPI(
    title="Chest X-ray GenAI API",
    description="Educational, non-diagnostic chest X-ray image analysis API",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png"
}


# --------------------------------------------------
# 2. MongoDB connection
# --------------------------------------------------

client = MongoClient("mongodb://localhost:27017/")

db = client["training_center"]

xray_uploads = db["chest_xray_uploads"]

# --------------------------------------------------
# Authentication request models
# --------------------------------------------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# --------------------------------------------------
# 3. Health check endpoint
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Chest X-ray GenAI API is running"
    }


# --------------------------------------------------
# 4. Upload X-ray image endpoint
# --------------------------------------------------

@app.post("/upload-xray")
async def upload_xray(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):

    # Validate image type
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPEG and PNG images are supported"
        )

    # Read uploaded image
    image_data = await file.read()

    # Validate file size
    if len(image_data) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must not exceed 10 MB"
        )

    if not image_data:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    # Generate unique ID and filename
    upload_id = str(uuid4())

    extension = ALLOWED_CONTENT_TYPES[file.content_type]

    stored_filename = f"{upload_id}{extension}"

    image_path = UPLOAD_DIR / stored_filename

    # Save image locally
    try:
        image_path.write_bytes(image_data)
    except OSError as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to save uploaded image"
        ) from error

    # Store metadata in MongoDB
    record = {
        "upload_id": upload_id,
        "original_filename": file.filename,
        "stored_filename": stored_filename,
        "content_type": file.content_type,
        "file_size": len(image_data),
        "status": "uploaded",
        "uploaded_at": datetime.now(timezone.utc),
        "user_id": current_user["user_id"]
    }

    try:
        xray_uploads.insert_one(record)
    except Exception as error:
        image_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Unable to save image metadata in MongoDB"
        ) from error

    return {
        "upload_id": upload_id,
        "filename": file.filename,
        "status": "uploaded",
        "message": (
            "Image uploaded. Call the analyze endpoint "
            "to generate an AI description."
        )
    }


# --------------------------------------------------
# 5. Analyze X-ray image using Groq Vision Model
# --------------------------------------------------

@app.post("/analyze/{upload_id}")
def analyze_xray(
    upload_id: str,
    current_user: dict = Depends(get_current_user)
):

    # Find uploaded image record
    record = xray_uploads.find_one(
        {
            "upload_id": upload_id,
            "user_id": current_user["user_id"]
        }
    )

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="X-ray upload not found"
        )
    # Locate image in uploads directory
    image_path = UPLOAD_DIR / record["stored_filename"]

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded image file not found"
        )

    # Generate AI description
    try:
        description = describe_image(image_path)

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="AI image analysis failed"
        ) from error

    # Save generated description in MongoDB
    xray_uploads.update_one(
        {"upload_id": upload_id},
        {
            "$set": {
                "status": "description_generated",
                "description": description
            }
        }
    )

    return {
        "upload_id": upload_id,
        "status": "description_generated",
        "description": description,
        "disclaimer": (
            "Educational demonstration only. "
            "This AI-generated description is not a "
            "medical diagnosis or clinical assessment."
        )
    }


# --------------------------------------------------
# 6. Retrieve previously generated analysis
# --------------------------------------------------

@app.get("/analysis/{upload_id}")
def get_analysis(
    upload_id: str,
    current_user: dict = Depends(get_current_user)
):

    # Retrieve existing record from MongoDB
    record = xray_uploads.find_one(
    {
        "upload_id": upload_id,
        "user_id": current_user["user_id"]
    },
    {"_id": 0}
)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="X-ray upload not found"
        )

    # Return saved metadata and description
    return record
@app.get("/analyses")
def get_all_analyses(
    current_user: dict = Depends(get_current_user)
):

    # Retrieve all X-ray records from MongoDB
    records = list(
    xray_uploads.find(
        {
            "user_id": current_user["user_id"]
        },
        {"_id": 0}
    ).sort("uploaded_at", -1)
)

    return {
        "total": len(records),
        "analyses": records
    }

# --------------------------------------------------
# 8. Retrieve original X-ray image
# --------------------------------------------------

@app.get("/image/{upload_id}")
def get_xray_image(
    upload_id: str,
    current_user: dict = Depends(get_current_user)
):

    # Find the image record in MongoDB
    record = xray_uploads.find_one(
    {
        "upload_id": upload_id,
        "user_id": current_user["user_id"]
    },
    {"_id": 0}
)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="X-ray upload not found"
        )

    # Support both old and new MongoDB records
    stored_filename = (
        record.get("stored_filename")
        or record.get("filename")
    )

    if not stored_filename:
        raise HTTPException(
            status_code=404,
            detail="Image filename not found"
        )

    # Resolve image path safely
    image_path = (UPLOAD_DIR / stored_filename).resolve()

    if image_path.parent != UPLOAD_DIR.resolve():
        raise HTTPException(
            status_code=400,
            detail="Invalid image filename"
        )

    # Check whether image exists
    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Original X-ray image not found on server"
        )

    # Return original image
    return FileResponse(
        path=image_path,
        media_type=record.get("content_type", "image/jpeg"),
        filename=stored_filename
    )

# --------------------------------------------------
# 9. User registration
# --------------------------------------------------

@app.post("/auth/register", status_code=201)
def register_user(user: RegisterRequest):

    name = user.name.strip()
    email = str(user.email).strip().lower()

    if len(name) < 2:
        raise HTTPException(
            status_code=400,
            detail="Name must contain at least 2 characters"
        )

    # bcrypt supports a maximum of 72 password bytes
    if len(user.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password must not exceed 72 UTF-8 bytes"
        )

    # Check whether email already exists
    if users_collection.find_one({"email": email}):
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    user_record = {
        "user_id": str(uuid4()),
        "name": name,
        "email": email,
        "password_hash": hash_password(user.password),
        "created_at": datetime.now(timezone.utc)
    }

    try:
        users_collection.insert_one(user_record)

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    return {
        "message": "User registered successfully",
        "user": {
            "user_id": user_record["user_id"],
            "name": name,
            "email": email
        }
    }


# --------------------------------------------------
# 10. User login
# --------------------------------------------------

@app.post("/auth/login")
def login_user(user: LoginRequest):

    email = str(user.email).strip().lower()

    # Find user by email
    existing_user = users_collection.find_one(
        {"email": email}
    )

    if (
        existing_user is None
        or not verify_password(
            user.password,
            existing_user["password_hash"]
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

    # Generate JWT
    access_token = create_access_token({
        "sub": existing_user["user_id"]
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": {
            "user_id": existing_user["user_id"],
            "name": existing_user["name"],
            "email": existing_user["email"]
        }
    }


# --------------------------------------------------
# 11. Get currently authenticated user
# --------------------------------------------------

@app.get("/auth/me")
def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return current_user