from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .config import Settings
from .errors import MediaError


def _font(settings: Settings, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(settings.font_path), size=size)
    except OSError as exc:
        raise MediaError("DejaVu Sans font could not be loaded") from exc


def _centered(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont, fill: str) -> None:
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((xy[0] - (box[2] - box[0]) / 2, xy[1]), text, font=font, fill=fill)


def generate_avatar(channel: dict[str, Any], output: Path, settings: Settings) -> dict[str, Any]:
    width, height = settings.video_width, settings.video_height
    background = channel["background"]
    accent = channel["accent"]
    base = tuple(int(background[index:index + 2], 16) for index in (1, 3, 5))
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        factor = int(35 * y / height)
        draw.line((0, y, width, y), fill=tuple(min(255, component + factor) for component in base))
    digest = sha256(channel["name"].encode()).digest()
    for index in range(8):
        x = 70 + (index * 137 + digest[index]) % 940
        y = 280 + (index * 211 + digest[index + 1]) % 1100
        radius = 18 + digest[index] % 35
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), outline=accent, width=4)
    draw.rounded_rectangle((250, 520, 830, 1120), radius=90, fill="#F4F7FB", outline=accent, width=12)
    draw.rounded_rectangle((330, 650, 750, 920), radius=55, fill=background, outline=accent, width=8)
    draw.ellipse((405, 730, 485, 810), fill=accent)
    draw.ellipse((595, 730, 675, 810), fill=accent)
    draw.rounded_rectangle((450, 850, 630, 875), radius=12, fill=accent)
    draw.line((540, 520, 540, 440), fill=accent, width=12)
    draw.ellipse((515, 405, 565, 455), fill=accent)
    draw.rounded_rectangle((170, 1080, 910, 1150), radius=30, fill=accent)
    _centered(draw, (540, 90), channel["display_name"].upper(), _font(settings, 76), "#FFFFFF")
    _centered(draw, (540, 205), "SYNTHETIC MEDIA", _font(settings, 38), accent)
    _centered(draw, (540, 1230), "ORIGINAL GENERATED AVATAR", _font(settings, 34), "#FFFFFF")
    _centered(draw, (540, 1370), "SOURCE-LINKED NEWS", _font(settings, 40), accent)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG")
    return {
        "path": str(output),
        "type": "original_programmatic_avatar",
        "real_person_likeness": False,
        "external_image_used": False,
        "generator": "Pillow geometric shapes",
    }
