import io
from pypdf import PdfReader


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages).strip()
    if name.endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")):
        try:
            import pytesseract
            from PIL import Image
            # Telugu + Hindi + English (install tesseract language packs: tel, hin, eng)
            return pytesseract.image_to_string(Image.open(io.BytesIO(data)), lang="eng+tel+hin").strip()
        except Exception as e:
            return f"[OCR unavailable: {e}. Install Tesseract OCR for Windows.]"
    return data.decode("utf-8", errors="ignore")
