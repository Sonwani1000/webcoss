import io
import uuid
from django.core.files.base import ContentFile
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import RadialGradiantColorMask
from django.conf import settings

def generate_qr_content(verification_id: uuid.UUID, base_url: str = "https://example.com") -> ContentFile:
    """Generate a styled QR code image for the given verification ID.
    Returns a Django ContentFile suitable for saving to an ImageField.
    """
    verify_url = f"{base_url}/verify/{verification_id}/"
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(verify_url)
    qr.make(fit=True)
    try:
        img = qr.make_image(
            image_factory=StyledPilImage,
            color_mask=RadialGradiantColorMask(
                center_color=(13, 110, 253), edge_color=(15, 23, 42)
            ),
        )
    except Exception:
        img = qr.make_image(fill_color="#0d6efd", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"qr_{verification_id}.png")

def create_qr(verification_id: uuid.UUID) -> ContentFile:
    """Convenient wrapper for admin actions.
    Uses SITE_URL from settings if defined, otherwise falls back to a default.
    """
    base_url = getattr(settings, "SITE_URL", "http://127.0.0.1:8000")
    return generate_qr_content(verification_id, base_url=base_url)


def generate_qr_for_url(url: str, filename: str) -> ContentFile:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    try:
        img = qr.make_image(
            image_factory=StyledPilImage,
            color_mask=RadialGradiantColorMask(
                center_color=(13, 110, 253), edge_color=(15, 23, 42)
            ),
        )
    except Exception:
        img = qr.make_image(fill_color="#0d6efd", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=filename)
