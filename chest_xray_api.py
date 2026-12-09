from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from pymongo import MongoClient

from vision import describe_image

app = FastAPI(title="Chest X-ray Demo API")

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
}

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

mongo = MongoClient("mongodb://localhost:27017/")
db = mongo["training_center"]
xray_uploads = db["chest_xray_uploads"]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload-xray")
async def upload_xray(file: UploadFile = File(...)):
    extension = ALLOWED_TYPES.get(file.content_type)

    if not extension:
        raise HTTPException(
            status_code=415,
            detail="Upload a JPEG or PNG image.",
        )

    image_bytes = await file.read(MAX_FILE_SIZE + 1)

    if not image_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    if len(image_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="The image must be 10 MB or smaller.",
        )

    upload_id = str(uuid4())
    saved_filename = f"{upload_id}{extension}"
    saved_path = UPLOAD_DIR / saved_filename

    try:
        saved_path.write_bytes(image_bytes)

        record = {
            "upload_id": upload_id,
            "filename": saved_filename,
            "original_filename": file.filename,
            "content_type": file.content_type,
            "size_bytes": len(image_bytes),
            "status": "uploaded",
        }
        xray_uploads.insert_one(record)

    except Exception:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Could not save the image and its metadata.",
        )

    return {
        "message": "Image uploaded. Call the analyze endpoint to generate an AI description.",
        "upload_id": upload_id,
        "filename": saved_filename,
        "content_type": file.content_type,
        "size_bytes": len(image_bytes),
    }


@app.post("/analyze/{upload_id}")
def analyze_xray(upload_id: str):
    record = xray_uploads.find_one(
        {"upload_id": upload_id},
        {"_id": 0},
    )

    if not record:
        raise HTTPException(status_code=404, detail="Upload ID not found.")

    image_path = UPLOAD_DIR / record["filename"]

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="The uploaded image file is missing.",
        )

    try:
        description = describe_image(image_path)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="The vision model could not process this image.",
        )

    xray_uploads.update_one(
        {"upload_id": upload_id},
        {
            "$set": {
                "status": "description_generated",
                "description": description,
            }
        },
    )

    return {
        "upload_id": upload_id,
        "description": description,
        "notice": (
            "AI-generated visual description only; not verified, "
            "not a clinical assessment, and not medical advice."
        ),
    }
