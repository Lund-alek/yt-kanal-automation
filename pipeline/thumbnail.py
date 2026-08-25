from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import visuals

WIDTH, HEIGHT = 1280, 720


def _font(size):
    for candidate in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def generate_thumbnail(topic, title, output_path):
    output_path = Path(output_path)
    bg_path = output_path.with_suffix(".bg.png")
    visuals.generate_image(topic, bg_path, width=WIDTH, height=HEIGHT)

    img = Image.open(bg_path).convert("RGB")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bar_height = 220
    draw.rectangle(
        [(0, HEIGHT - bar_height), (WIDTH, HEIGHT)], fill=(0, 0, 0, 160)
    )

    font = _font(64)
    words = title.split()
    lines, line = [], ""
    for w in words:
        test = f"{line} {w}".strip()
        if draw.textlength(test, font=font) > WIDTH - 80:
            lines.append(line)
            line = w
        else:
            line = test
    if line:
        lines.append(line)
    lines = lines[:2]

    y = HEIGHT - bar_height + 30
    for l in lines:
        draw.text((40, y), l, font=font, fill=(255, 255, 255, 255))
        y += 74

    combined = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    combined.save(output_path, quality=92)
    bg_path.unlink(missing_ok=True)
    return output_path
