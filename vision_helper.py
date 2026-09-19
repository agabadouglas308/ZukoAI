import base64
import logging
import requests
from config import AGNES_API_KEY, AGNES_VISION_URL, AGNES_VISION_MODEL

logger = logging.getLogger(__name__)

TIMEOUT = 60


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("utf-8")


def _mime_for(filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1]
    return {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "gif": "image/gif",
        "bmp": "image/bmp",
        "webp": "image/webp",
    }.get(ext, "image/png")


def describe_image(image_bytes: bytes, filename: str, user_prompt: str = "") -> str:
    """
    Send an image to Agnes AI vision model and get a description back.
    Falls back to an empty string on any failure.
    """
    if not AGNES_API_KEY:
        logger.warning("AGNES_API_KEY not set; skipping vision analysis.")
        return ""

    mime = _mime_for(filename)
    b64 = _b64(image_bytes)

    if not user_prompt.strip():
        user_prompt = "Describe this image in detail. If it contains text, extract it."

    payload = {
        "model": AGNES_VISION_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                    },
                ],
            }
        ],
        "max_tokens": 800,
    }

    headers = {
        "Authorization": f"Bearer {AGNES_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        r = requests.post(AGNES_VISION_URL, headers=headers, json=payload, timeout=TIMEOUT)
        if r.status_code != 200:
            logger.error(f"Agnes vision HTTP {r.status_code}: {r.text[:300]}")
            return ""

        data = r.json()
        # OpenAI-compatible response
        choices = data.get("choices") or []
        if choices:
            msg = choices[0].get("message", {})
            content = msg.get("content")
            if isinstance(content, str):
                return content.strip()
            if isinstance(content, list):
                # some providers return list of parts
                parts = []
                for p in content:
                    if isinstance(p, dict) and p.get("type") == "text":
                        parts.append(p.get("text", ""))
                return "\n".join(parts).strip()

        # Some providers return {"data": [{"text": "..."}]}
        if "data" in data and isinstance(data["data"], list) and data["data"]:
            return str(data["data"][0].get("text", "")).strip()

        logger.warning(f"Unexpected vision response shape: {str(data)[:300]}")
        return ""

    except requests.exceptions.RequestException as e:
        logger.error(f"Agnes vision request failed: {e}")
        return ""
    except Exception as e:
        logger.error(f"Agnes vision unexpected error: {e}")
        return ""


def transcribe_pdf_text(file_bytes: bytes) -> str:
    """Best-effort PDF text extraction using pypdf if available."""
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            logger.warning("No PDF library installed. Skipping PDF text extraction.")
            return ""

    try:
        from io import BytesIO
        reader = PdfReader(BytesIO(file_bytes))
        parts = []
        for page in reader.pages[:20]:  # cap to first 20 pages
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text)
        return "\n\n".join(parts).strip()
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        return ""


def transcribe_docx_text(file_bytes: bytes) -> str:
    """Extract text from a .docx file."""
    try:
        from docx import Document
        from io import BytesIO
        doc = Document(BytesIO(file_bytes))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(parts).strip()
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""
