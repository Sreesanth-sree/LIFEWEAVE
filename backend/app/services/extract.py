import io

from pypdf import PdfReader

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def extract_text(filename: str, data: bytes) -> str:
    """Extract plain text from a PDF, image (OCR) or plain-text upload."""
    name = (filename or "").lower()

    if name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(
                (page.extract_text() or "") for page in reader.pages
            ).strip()
        except Exception as exc:
            raise ValueError(f"Could not read this PDF: {exc}") from exc

    if name.endswith(IMAGE_EXTENSIONS):
        try:
            import pytesseract
            from PIL import Image
        except ImportError as exc:
            raise ValueError(
                "Image OCR is not installed on the server. "
                "Install Tesseract OCR and the pytesseract/Pillow packages."
            ) from exc

        try:
            # Telugu + Hindi + English (Tesseract language packs: tel, hin, eng)
            return pytesseract.image_to_string(
                Image.open(io.BytesIO(data)), lang="eng+tel+hin"
            ).strip()
        except Exception as exc:
            raise ValueError(
                "OCR failed. Install Tesseract with the eng, tel and hin "
                f"language packs. Details: {exc}"
            ) from exc

    try:
        return data.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise ValueError(
            "Unsupported file type. Upload a PDF, image or UTF-8 text file."
        ) from exc
