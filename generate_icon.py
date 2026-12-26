from PIL import Image, ImageDraw

def create_app_icon(png_path="app_icon.png", ico_path="app_icon.ico"):
    size = (256, 256)
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Dark rounded background circle
    margin = 12
    draw.ellipse([margin, margin, size[0] - margin, size[1] - margin], fill=(30, 30, 46, 255), outline=(137, 180, 250, 255), width=6)

    # Outer glowing ring
    draw.ellipse([margin + 16, margin + 16, size[0] - margin - 16, size[1] - margin - 16], outline=(114, 135, 253, 180), width=4)

    # Microphone Body (Pill)
    mic_box = [108, 64, 148, 136]
    draw.rounded_rectangle(mic_box, radius=20, fill=(137, 180, 250, 255))

    # Microphone Arc / Stand
    arc_box = [84, 96, 172, 160]
    draw.arc(arc_box, start=0, end=180, fill=(137, 180, 250, 255), width=6)

    # Stand line & base
    draw.line([128, 160, 128, 188], fill=(137, 180, 250, 255), width=6)
    draw.line([100, 188, 156, 188], fill=(137, 180, 250, 255), width=6)

    # Soundwave bars
    draw.line([64, 116, 64, 140], fill=(243, 139, 168, 255), width=5)
    draw.line([48, 122, 48, 134], fill=(243, 139, 168, 200), width=4)
    draw.line([192, 116, 192, 140], fill=(166, 227, 161, 255), width=5)
    draw.line([208, 122, 208, 134], fill=(166, 227, 161, 200), width=4)

    # Save PNG and ICO
    image.save(png_path, "PNG")
    
    # Resize for ICO format
    ico_image = image.resize((64, 64), Image.Resampling.LANCZOS)
    ico_image.save(ico_path, format="ICO", sizes=[(64, 64), (32, 32), (16, 16)])
    print(f"Generated icons: {png_path}, {ico_path}")

if __name__ == "__main__":
    create_app_icon()
