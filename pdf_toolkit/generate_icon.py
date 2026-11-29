"""
generate_icon.py
Generates a polished, modern, native Windows application icon for PDF Studio Pro.
Outputs assets/icon.ico and assets/icon.png.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def create_app_icon():
    assets_dir = Path(__file__).parent / "assets"
    assets_dir.mkdir(exist_ok=True)

    size = 1024
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Subtle drop shadow behind the squircle
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle(
        [90, 110, 934, 954],
        radius=190,
        fill=(0, 0, 0, 130)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=30))
    img.paste(shadow, (0, 0), shadow)

    # 2. Main Squircle App Container (Modern Dark Gradient Look)
    # We can draw the squircle with a rich dark slate background
    draw.rounded_rectangle(
        [80, 80, 944, 944],
        radius=190,
        fill="#121526",
        outline="#6366f1",
        width=16
    )

    # Inner subtle glow/border
    draw.rounded_rectangle(
        [96, 96, 928, 928],
        radius=174,
        outline="#232742",
        width=6
    )

    # 3. Secondary back document sheet (representing multi-document / merge / split)
    draw.rounded_rectangle(
        [320, 190, 770, 780],
        radius=30,
        fill="#262c47",
        outline="#384166",
        width=4
    )

    # 4. Main Front Document Sheet (Crisp White / Light Slate)
    doc_left = 254
    doc_top = 240
    doc_right = 724
    doc_bottom = 830
    fold_size = 140

    # Main body polygon (sheet with cut-off top right corner)
    doc_points = [
        (doc_left, doc_top + 24),
        (doc_left + 24, doc_top),
        (doc_right - fold_size, doc_top),
        (doc_right, doc_top + fold_size),
        (doc_right, doc_bottom - 24),
        (doc_right - 24, doc_bottom),
        (doc_left + 24, doc_bottom),
        (doc_left, doc_bottom - 24),
    ]
    draw.polygon(doc_points, fill="#f8fafc")

    # Shadow under the folded corner
    fold_shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    f_shadow_draw = ImageDraw.Draw(fold_shadow)
    f_shadow_draw.polygon([
        (doc_right - fold_size, doc_top),
        (doc_right - fold_size, doc_top + fold_size),
        (doc_right, doc_top + fold_size),
    ], fill=(0, 0, 0, 100))
    fold_shadow = fold_shadow.filter(ImageFilter.GaussianBlur(radius=8))
    img.paste(fold_shadow, (0, 0), fold_shadow)

    # The folded flap triangle
    draw.polygon([
        (doc_right - fold_size, doc_top),
        (doc_right - fold_size, doc_top + fold_size),
        (doc_right, doc_top + fold_size)
    ], fill="#cbd5e1", outline="#94a3b8", width=3)

    # 5. Prominent Vibrant "PDF" Red/Indigo Badge on Document
    badge_x0 = 310
    badge_y0 = 380
    badge_x1 = 668
    badge_y1 = 510
    draw.rounded_rectangle(
        [badge_x0, badge_y0, badge_x1, badge_y1],
        radius=24,
        fill="#e11d48", # Vibrant Crimson PDF Red
        outline="#be123c",
        width=4
    )

    # "PDF" Text
    try:
        font_pdf = ImageFont.truetype("segoeuib.ttf", 84)
    except Exception:
        font_pdf = ImageFont.load_default()

    bbox = font_pdf.getbbox("PDF")
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    tx = badge_x0 + (badge_x1 - badge_x0 - text_w) / 2
    ty = badge_y0 + (badge_y1 - badge_y0 - text_h) / 2 - 8
    draw.text((tx, ty), "PDF", fill="#ffffff", font=font_pdf)

    # 6. Stylized content lines below badge
    line_y = 570
    draw.rounded_rectangle([320, line_y, 658, line_y + 20], radius=10, fill="#94a3b8")
    line_y += 46
    draw.rounded_rectangle([320, line_y, 600, line_y + 20], radius=10, fill="#cbd5e1")
    line_y += 46
    draw.rounded_rectangle([320, line_y, 520, line_y + 20], radius=10, fill="#cbd5e1")

    # 7. Sleek "PRO" Floating Badge in Emerald / Indigo
    pro_x0 = 590
    pro_y0 = 740
    pro_x1 = 780
    pro_y1 = 810
    draw.rounded_rectangle(
        [pro_x0, pro_y0, pro_x1, pro_y1],
        radius=20,
        fill="#6366f1",
        outline="#ffffff",
        width=6
    )
    try:
        font_pro = ImageFont.truetype("segoeuib.ttf", 38)
    except Exception:
        font_pro = ImageFont.load_default()
    p_bbox = font_pro.getbbox("PRO")
    ptw = p_bbox[2] - p_bbox[0]
    pth = p_bbox[3] - p_bbox[1]
    ptx = pro_x0 + (pro_x1 - pro_x0 - ptw) / 2
    pty = pro_y0 + (pro_y1 - pro_y0 - pth) / 2 - 4
    draw.text((ptx, pty), "PRO", fill="#ffffff", font=font_pro)

    # Save high-res PNG
    png_path = assets_dir / "icon.png"
    img_512 = img.resize((512, 512), Image.Resampling.LANCZOS)
    img_512.save(png_path, format="PNG")
    print(f"Saved PNG to: {png_path}")

    # Generate multi-size Windows ICO
    ico_path = assets_dir / "icon.ico"
    icon_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)]
    img.save(
        ico_path,
        format="ICO",
        sizes=icon_sizes
    )
    print(f"Saved ICO to: {ico_path}")

if __name__ == "__main__":
    create_app_icon()
