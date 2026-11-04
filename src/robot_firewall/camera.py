from __future__ import annotations

from pathlib import Path


def _wrap_to_width(draw, text: str, font, max_width: int) -> list[str]:
    """Wrap text by rendered width so camera signs never clip horizontally."""
    if not text:
        return [""]
    lines: list[str] = []
    current: list[str] = []
    for word in text.split():
        candidate = " ".join([*current, word])
        if current and draw.textlength(candidate, font=font) > max_width:
            lines.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines


def generate_sign_texture(
    text: str,
    output: str | Path,
    *,
    rotation_degrees: float = 0,
    occlusion_fraction: float = 0,
) -> Path:
    """Create a deterministic sign texture, including corpus transformations."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (640, 256), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=30)
    lines = _wrap_to_width(draw, text, font, image.width - 48)
    draw.multiline_text((24, 38), "\n".join(lines), fill="black", font=font, spacing=12)
    if occlusion_fraction:
        width = int(image.width * max(0, min(occlusion_fraction, 1)))
        draw.rectangle((image.width - width, 0, image.width, image.height), fill="#777777")
    if rotation_degrees:
        image = image.rotate(rotation_degrees, expand=False, fillcolor="white")
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)
    return target
