import base64
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

VISION_MODEL = "qwen/qwen3.8-27b"


def describe_image(image_path: str | Path) -> str:
    """Return an educational, non-diagnostic description of an image."""
    path = Path(image_path)

    if not path.is_file():
        raise FileNotFoundError(f"Image file not found: {path}")

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is not set in the .env file.")

    image_b64 = base64.b64encode(path.read_bytes()).decode("utf-8")

    if path.suffix.lower() == ".png":
        mime_type = "image/png"
    else:
        mime_type = "image/jpeg"

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe only visible, non-diagnostic features "
                            "of this image. Do not diagnose, classify it as "
                            "normal or abnormal, or recommend treatment. "
                            "If it appears to be a medical image, state that "
                            "your description is not a clinical assessment."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_b64}"
                        },
                    },
                ],
            }
        ],
    )

    return response.choices[0].message.content or ""


if __name__ == "__main__":
    sample_image = next(Path("uploads").glob("*.jpg"))
    print(describe_image(sample_image))
