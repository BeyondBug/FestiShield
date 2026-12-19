"""Local-only image decoding. Never follow a decoded URI."""

from io import BytesIO
import subprocess
from PIL import Image, ImageOps, UnidentifiedImageError


def extract(body, mode):
    try:
        with Image.open(BytesIO(body), formats=("PNG", "JPEG", "WEBP")) as image:
            if image.width * image.height > 12000000 or max(image.size) > 6500:
                raise ValueError("Choose a smaller image (up to 12 MP).")
            image = ImageOps.exif_transpose(image)
            image.thumbnail((2600, 2600))
            gray = image.convert("RGBA")
            frame = Image.new("L", image.size, 255)
            frame.paste(gray.convert("L"), mask=gray.getchannel("A"))
            buf = BytesIO()
            frame.save(buf, "PNG")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise ValueError("Choose a valid PNG, JPG or WebP image.") from e
    qr = mode == "qr"
    cmd = (
        ["zbarimg", "--quiet", "--nodbus", "-Sdisable", "-Sqrcode.enable", "--raw", "-"]
        if qr
        else ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"]
    )
    p = subprocess.run(cmd, input=buf.getvalue(), capture_output=True, timeout=12)
    result = p.stdout.decode(errors="replace").strip()
    if p.returncode or not result:
        raise ValueError(
            "QR code not found. Crop around one square code."
            if qr
            else "No readable text found. Try a clearer English screenshot."
        )
    if qr and len(result.splitlines()) != 1:
        raise ValueError("Crop to one QR code with a single line of text.")
    if len(result) > 4000:
        raise ValueError("Crop to a shorter message (4,000 characters maximum).")
    return result
