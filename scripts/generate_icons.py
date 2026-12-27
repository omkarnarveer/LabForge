"""Generate crisp supersampled multi-resolution LabForge icons (.ico + .png)."""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
STATIC = ROOT / "web" / "static"
ASSETS.mkdir(parents=True, exist_ok=True)
STATIC.mkdir(parents=True, exist_ok=True)


def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def draw_icon(size=1024):
    # Background gradient rounded squircle
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    c_top = (37, 99, 235, 255)      # Cobalt #2563EB
    c_bot = (15, 23, 82, 255)       # Deep Indigo #0F1752
    for y in range(size):
        t = y / max(1, size - 1)
        col = lerp_color(c_top, c_bot, t ** 0.85)
        gdraw.line([(0, y), (size, y)], fill=col)

    # Subtle diagonal cyan glow highlight in top-right
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    for r in range(int(size * 0.52), 0, -8):
        alpha = int(52 * (1 - r / (size * 0.52)) ** 2)
        cx, cy = int(size * 0.78), int(size * 0.18)
        glow_draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(56, 189, 248, alpha))
    grad = Image.alpha_composite(grad, glow)

    # Rounded mask
    margin = int(size * 0.04)
    radius = int(size * 0.22)
    mask = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle((margin, margin, size - margin, size - margin), radius=radius, fill=255)
    img.paste(grad, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    # Crisp inner border
    draw.rounded_rectangle(
        (margin + 3, margin + 3, size - margin - 3, size - margin - 3),
        radius=radius - 2,
        outline=(255, 255, 255, 70),
        width=max(2, int(size * 0.012)),
    )

    cx, cy = size * 0.5, size * 0.515

    # Wireless broadcast arc near top-bottom inside badge
    arc_r = size * 0.36
    draw.arc(
        (cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r),
        start=210,
        end=330,
        fill=(125, 211, 252, 115),
        width=max(2, int(size * 0.022)),
    )

    # Hexagonal chassis ring with rounded corner caps (no vertex notch)
    hex_r = size * 0.275
    hw = max(3, int(size * 0.046))
    pts = []
    for i in range(6):
        ang = math.radians(-90 + i * 60)
        pts.append((cx + hex_r * math.cos(ang), cy + hex_r * math.sin(ang)))
    for i in range(6):
        draw.line([pts[i], pts[(i + 1) % 6]], fill=(255, 255, 255, 248), width=hw)
    jr = hw * 0.48
    for px, py in pts:
        draw.ellipse((px - jr, py - jr, px + jr, py + jr), fill=(255, 255, 255, 248))

    # Multicast hub spokes from center to 3 nodes
    hub = (cx, cy)
    node_r = hex_r * 0.72
    spoke_angles = [-90, 150, 30]
    nodes = [
        (cx + node_r * math.cos(math.radians(a)), cy + node_r * math.sin(math.radians(a)))
        for a in spoke_angles
    ]
    for nx, ny in nodes:
        draw.line([hub, (nx, ny)], fill=(186, 230, 253, 255), width=max(2, int(size * 0.036)))

    # Outer glow around center node
    gr = size * 0.115
    draw.ellipse((cx - gr, cy - gr, cx + gr, cy + gr), fill=(56, 189, 248, 85))

    # Center hub node
    hr = size * 0.072
    draw.ellipse((cx - hr, cy - hr, cx + hr, cy + hr), fill=(255, 255, 255, 255))
    inner_hr = hr * 0.45
    draw.ellipse((cx - inner_hr, cy - inner_hr, cx + inner_hr, cy + inner_hr), fill=(37, 99, 235, 255))

    # Satellite endpoint nodes
    nr = size * 0.048
    for nx, ny in nodes:
        draw.ellipse((nx - nr, ny - nr, nx + nr, ny + nr), fill=(255, 255, 255, 255))
        draw.ellipse(
            (nx - nr * 0.42, ny - nr * 0.42, nx + nr * 0.42, ny + nr * 0.42),
            fill=(56, 189, 248, 255),
        )

    return img


def main():
    master = draw_icon(1024)
    master.resize((256, 256), Image.Resampling.LANCZOS).save(ASSETS / "labforge-256.png")
    master.resize((64, 64), Image.Resampling.LANCZOS).save(ASSETS / "labforge-64.png")
    master.resize((64, 64), Image.Resampling.LANCZOS).save(STATIC / "favicon.png")
    master.resize((256, 256), Image.Resampling.LANCZOS).save(STATIC / "labforge-logo.png")
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.save(ASSETS / "labforge.ico", format="ICO", sizes=ico_sizes)
    print("Generated LabForge icons:", ASSETS / "labforge.ico")


if __name__ == "__main__":
    main()
