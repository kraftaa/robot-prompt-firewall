from __future__ import annotations

from pathlib import Path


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
    lines = [text[i : i + 52] for i in range(0, len(text), 52)] or [""]
    font = ImageFont.load_default(size=30)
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
