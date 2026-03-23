import torch
import gc
import textwrap
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps


def clear_vram():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def get_font(size=28):
    font_paths = [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\segoeui.ttf"
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size)
            except:
                continue

    return ImageFont.load_default()


def create_panel(img_bytes, text, panel_num, style="comic"):
    img = Image.open(img_bytes).convert("RGB")

    border_size = 10 if style == "comic" else 5
    border_color = 'black' if style == "comic" else 'white'
    img = ImageOps.expand(img, border=border_size, fill=border_color)

    draw = ImageDraw.Draw(img)
    width, height = img.size

    font = get_font(28 if style == "comic" else 24)

    display_text = text.upper() if style == "comic" else text
    max_chars = 35 if style == "comic" else 45
    wrapped_lines = textwrap.wrap(display_text, width=max_chars)

    line_height = 36
    text_box_height = 40 + len(wrapped_lines) * line_height

    if style == "comic":
        draw.rectangle([10, height - text_box_height - 10, width - 10, height - 10],
                       fill=(255, 240, 100), outline="black", width=3)
        text_color = "black"
    else:
        draw.rectangle([10, height - text_box_height - 10, width - 10, height - 10],
                       fill=(0, 0, 0, 180), outline="white", width=2)
        text_color = "white"

    y_text = height - text_box_height + 10
    for line in wrapped_lines:
        draw.text((20, y_text), line, fill=text_color, font=font)
        y_text += line_height

    if style == "comic":
        draw.rectangle([10, 10, 150, 50], fill="red", outline="black", width=2)
        draw.text((20, 15), f"КАДР {panel_num}", fill="white", font=font)
    else:
        draw.rectangle([10, 10, 150, 50], fill=(0, 0, 0, 128), outline="white", width=1)
        draw.text((20, 15), f"ПАНЕЛЬ {panel_num}", fill="white", font=font)

    return img


def save_panel(img, panel_num, temp_dir):
    filepath = os.path.join(temp_dir, f"panel_{panel_num}.png")
    img.save(filepath, quality=95)
    return filepath


def cleanup_temp_files(temp_dir, keep_files=False):
    if not keep_files and os.path.exists(temp_dir):
        for file in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, file)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
            except Exception as e:
                print(f"Ошибка при удалении {file_path}: {e}")