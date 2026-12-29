"""Combined no-fill drawing BG134 (top) + LDO134 (bottom), outline only."""
from PIL import Image, ImageDraw
bg = Image.open("bg134_x2_nofill.png")    # 2009x1593, scale2
ldo = Image.open("ldo134_nofill.png")     # scale3
ldo = ldo.resize((int(ldo.width*2/3), int(ldo.height*2/3)))
W = max(bg.width, ldo.width) + 20
H = bg.height + ldo.height + 90
img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
d.text((10, 8), "Mission134A BG x2 1004.9x796.5um=800,392um2 (-4.0% vs M121) NO FILLS", fill="black")
img.paste(bg, (10, 30))
y = 30 + bg.height + 10
d.text((10, y), "Mission134A LDO 556.1x448.4um=249,355um2 (-13.5% vs M131) NO FILLS", fill="black")
img.paste(ldo, (10, y+20))
img.save("bg_ldo134_nofill.png")
img.save("/home/hatch/workspace/bg_ldo134_nofill.png")
print("combined", img.size)
