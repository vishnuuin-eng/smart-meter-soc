from PIL import Image
import os
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),"fullchip142_gds_nofill.png")
im=Image.open(p); assert im.size==(4180,4410), im.size
assert os.path.getsize(p)>500000
print("probe142 PASS",im.size,os.path.getsize(p))
