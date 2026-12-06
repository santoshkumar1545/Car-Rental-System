"""Input sanitization and uploaded file magic-byte validation utilities."""
import html
import re


def sanitize_text(value: str) -> str:
    """Strip ASCII control characters and escape HTML tags to mitigate XSS/injection."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value.strip())
    return html.escape(cleaned, quote=False)


def validate_file_magic_bytes(content: bytes, ext: str) -> bool:
    """Verify binary file header matches the declared image or PDF extension."""
    if len(content) < 4:
        return False

    ext_lower = ext.lower()
    if ext_lower in {".jpg", ".jpeg"}:
        return content.startswith(b"\xff\xd8\xff")
    if ext_lower == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if ext_lower == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext_lower == ".pdf":
        return content.startswith(b"%PDF-")
    return False
