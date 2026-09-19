import os
import re
import logging
import time
from io import BytesIO

import requests
from PIL import Image

from config import AGNES_API_KEY

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ── Agnes Image 2.1 Flash API ───────────────────
AGNES_IMAGE_URL = "https://apihub.agnes-ai.com/v1/images/generations"
AGNES_IMAGE_MODEL = "agnes-image-2.1-flash"

# Size tiers (1K / 2K / 3K / 4K) paired with aspect ratios
# If you prefer raw dimensions, pass size="1024x768" and the API accepts both.
VALID_RATIOS = {"1:1", "16:9", "9:16", "3:4", "4:3", "2:3", "3:2", "21:9"}
VALID_TIERS = {"1K", "2K", "3K", "4K"}


def sanitize_filename(text, max_length=50):
    """Make a string safe for use in filenames."""
    text = re.sub(r'[^\w\-]', '_', text)
    return text[:max_length]


def save_image_from_bytes(image_bytes, base_filename):
    os.makedirs("generated", exist_ok=True)
    timestamp = int(time.time())
    filename = f"generated/{base_filename}_{timestamp}.png"
    with open(filename, "wb") as f:
        f.write(image_bytes)
    logger.info(f"Image saved to {filename}")
    return filename


def _resolve_size(size_param):
    """
    Accept either:
      - a raw dimension string like '1024x768'
      - a tier like '1K' or '2K'
    Returns a string ready to send to Agnes.
    """
    if not size_param:
        return "1024x1024"
    s = str(size_param).strip()
    if "x" in s.lower():
        # raw dimensions
        return s.lower()
    if s.upper() in VALID_TIERS:
        return s.upper()
    return "1024x1024"


def generate_image(prompt, style="realistic", height=1024, width=1024,
                   ratio="1:1", size_tier=None, response_format="url"):
    """
    Generate an image using the Agnes Image 2.1 Flash API.

    Returns:
        (success: bool, result: str)
        - success=True  -> result is the saved file path
        - success=False -> result is an error message
    """
    style_prompts = {
        "realistic":  "photorealistic, high quality, detailed, natural lighting",
        "artistic":   "digital art, artistic, creative, colorful, expressive",
        "minimalist": "minimalist, clean, simple, modern, negative space",
        "tech":       "technology, futuristic, digital, neon accents, cyberpunk",
        "ugandan":    "Uganda, East Africa, vibrant, cultural, warm natural light",
    }

    style_text = style_prompts.get(style, "")
    full_prompt = f"{prompt}, {style_text}, masterpiece, best quality".strip(", ")

    if not AGNES_API_KEY:
        return False, "AGNES_API_KEY not set in config.py"

    # Size resolution: prefer explicit tier, fall back to width x height
    if size_tier:
        resolved_size = _resolve_size(size_tier)
    else:
        resolved_size = f"{int(width)}x{int(height)}"

    if ratio not in VALID_RATIOS:
        ratio = "1:1"

    headers = {
        "Authorization": f"Bearer {AGNES_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": AGNES_IMAGE_MODEL,
        "prompt": full_prompt,
        "size": resolved_size,
        "ratio": ratio,
        "extra_body": {
            "response_format": response_format
        },
    }

    try:
        logger.info(f"Requesting image from Agnes ({resolved_size} @ {ratio}): {full_prompt[:90]}...")
        response = requests.post(AGNES_IMAGE_URL, headers=headers, json=payload, timeout=180)

        if response.status_code != 200:
            logger.error(f"Agnes HTTP {response.status_code}: {response.text[:400]}")
            return False, f"HTTP {response.status_code}: {response.text[:200]}"

        data = response.json()
        entries = data.get("data") or []
        if not entries:
            logger.error(f"Agnes returned no data: {str(data)[:300]}")
            return False, "No image data returned from Agnes."

        first = entries[0]

        # Prefer URL. Download it, save locally.
        if response_format == "url" and first.get("url"):
            image_url = first["url"]
            img_resp = requests.get(image_url, timeout=60)
            if img_resp.status_code != 200:
                return False, f"Failed to download image: HTTP {img_resp.status_code}"
            base_name = sanitize_filename(f"{style}_{prompt}")
            path = save_image_from_bytes(img_resp.content, base_name)
            return True, path

        # Base64 path
        b64 = first.get("b64_json") or first.get("base64")
        if b64:
            import base64
            image_bytes = base64.b64decode(b64)
            base_name = sanitize_filename(f"{style}_{prompt}")
            path = save_image_from_bytes(image_bytes, base_name)
            return True, path

        # Some providers return a fallback field
        if first.get("image_url"):
            img_resp = requests.get(first["image_url"], timeout=60)
            if img_resp.status_code == 200:
                base_name = sanitize_filename(f"{style}_{prompt}")
                path = save_image_from_bytes(img_resp.content, base_name)
                return True, path

        return False, "Agnes response had no url or b64_json field."

    except requests.exceptions.RequestException as e:
        logger.error(f"Agnes request failed: {e}")
        return False, f"Request failed: {e}"
    except Exception as e:
        logger.error(f"Image processing failed: {e}", exc_info=True)
        return False, f"Unexpected error: {e}"


if __name__ == "__main__":
    ok, result = generate_image("a beautiful Ugandan landscape at sunrise", style="ugandan")
    print(("OK: " if ok else "FAIL: ") + str(result))