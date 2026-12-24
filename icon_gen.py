import math
from pathlib import Path
from PIL import Image, ImageDraw

ICON_SIZE = 128

def generate_icon(path: Path):
    img = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (10, 8, 16, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = ICON_SIZE / 2, ICON_SIZE / 2

    for y in range(ICON_SIZE):
        for x in range(ICON_SIZE):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            angle = math.atan2(dy, dx)
            spiral = math.sin(r * 0.22 - angle * 3.0)
            edge = max(0.0, 1.0 - r / (ICON_SIZE / 2))
            intensity = max(0.0, spiral * edge)
            if intensity <= 0.01:
                continue
            r_col = int(10 + 180 * intensity)
            g_col = int(8 + 130 * intensity)
            b_col = int(16 + 255 * intensity)
            r_col = min(255, max(0, r_col))
            g_col = min(255, max(0, g_col))
            b_col = min(255, max(0, b_col))
            draw.point((x, y), fill=(r_col, g_col, b_col, 255))

    img.save(path)

if __name__ == "__main__":
    from config import ICON_FILE
    generate_icon(ICON_FILE)
    print(f"Icon generated: {ICON_FILE}")
