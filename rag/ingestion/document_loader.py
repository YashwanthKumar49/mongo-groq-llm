
from pathlib import Path
import pymupdf


def load_pdf(file_path: str) -> list[dict]:
    """
    Load a PDF and extract text page by page.

    Args:
        file_path: Path to the PDF document.

    Returns:
        A list containing extracted text and source metadata.
    """

    pdf_path = Path(file_path)

    # Validate that the PDF exists
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    documents = []

    # Open the PDF
    with pymupdf.open(pdf_path) as pdf:

        # Extract text from each page
        for page_number, page in enumerate(pdf, start=1):

            text = page.get_text("text").strip()

            # Ignore pages without extractable text
            if not text:
                continue

            documents.append({
                "text": text,
                "metadata": {
                    "source": pdf_path.name,
                    "file_path": str(pdf_path.resolve()),
                    "page": page_number,
                    "file_type": "pdf"
                }
            })

    return documents
