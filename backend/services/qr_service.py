import os
import socket
import qrcode
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QR_DIR = os.path.join(BASE_DIR, "generated_qr")
os.makedirs(QR_DIR, exist_ok=True)


def get_server_base_url() -> str:
    """Retrieve full base URL for smartphone QR scanning.

    Priority order:
      1. AGRITRACE_BASE_URL environment variable (set by run.py or the user)
      2. Auto-detect the local LAN IP (for phones on same Wi-Fi)
      3. Fallback to localhost
    """
    env_url = os.environ.get("AGRITRACE_BASE_URL")
    if env_url:
        return env_url.rstrip("/")

    # Detect local LAN IP so phones on the same Wi-Fi can scan QR codes
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        port = os.environ.get("PORT", "8000")
        return f"http://{ip}:{port}"
    except Exception:
        port = os.environ.get("PORT", "8000")
        return f"http://localhost:{port}"


def get_product_trace_url(crop_id_str: str, base_url: str = "") -> str:
    """Build the full traceability URL that gets embedded in the QR code."""
    if not base_url:
        base_url = get_server_base_url()
    return f"{base_url.rstrip('/')}/trace/{crop_id_str}"


def generate_crop_qr(crop_id_str: str, base_url: str = "") -> dict:
    """
    Generate a QR code for a single product (crop_id only).
    The QR encodes the product traceability URL so any smartphone camera
    opens the complete farm-to-shop journey page directly.
    """
    full_url = get_product_trace_url(crop_id_str, base_url)

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(full_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#1b4332", back_color="white")

    filename = f"QR_{crop_id_str}.png"
    filepath = os.path.join(QR_DIR, filename)
    img.save(filepath)

    return {
        "filename": filename,
        "filepath": filepath,
        "relative_url": f"/generated_qr/{filename}",
        "trace_url": full_url,
    }


def generate_crop_shop_qr(crop_id_str: str, shop_code_str: str, base_url: str = "") -> dict:
    """
    Generate a QR code linked to the complete product trace for a crop.
    The QR encodes only the product-level traceability URL (not shop-specific)
    so scanning it always shows the full Farm → Shop → Customer journey.
    """
    full_url = get_product_trace_url(crop_id_str, base_url)

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(full_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="#1b4332", back_color="white")

    # Keep the per-shop filename for backward-compat with existing QRRecord rows
    filename = f"QR_{crop_id_str}_{shop_code_str}.png"
    filepath = os.path.join(QR_DIR, filename)
    img.save(filepath)

    return {
        "filename": filename,
        "filepath": filepath,
        "relative_url": f"/generated_qr/{filename}",
        "trace_url": full_url,
    }
