from PIL import Image, ImageDraw

def create_altron_icon():
    # 1. Create a dark background image (256x256)
    size = 256
    img = Image.new('RGBA', (size, size), color=(15, 15, 20, 255))
    draw = ImageDraw.Draw(img)

    # 2. Draw a futuristic neon blue ring
    neon_blue = (0, 191, 255, 255)
    draw.ellipse((20, 20, 236, 236), outline=neon_blue, width=12)
    draw.ellipse((35, 35, 221, 221), outline=(0, 100, 150, 150), width=4)

    # 3. Draw the ALTRON "A" logo
    # Left leg
    draw.line((128, 70, 75, 190), fill=neon_blue, width=18)
    # Right leg
    draw.line((128, 70, 181, 190), fill=neon_blue, width=18)
    # Crossbar
    draw.line((98, 145, 158, 145), fill=neon_blue, width=18)

    # 4. Save it as a proper Windows .ico file
    img.save('ALTRON.ico', format='ICO', sizes=[(256, 256)])
    print("✅ ALTRON.ico has been successfully created in your folder!")

if __name__ == "__main__":
    create_altron_icon()
    