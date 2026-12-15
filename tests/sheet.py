import sys
from PIL import Image
out, files = sys.argv[1], sys.argv[2:]
ims = [Image.open(f).convert('RGB') for f in files]
if not ims:
    sys.exit('no screenshots')
w = 640
h = int(ims[0].size[1] * w / ims[0].size[0])
rows = (len(ims) + 1) // 2
sheet = Image.new('RGB', (w * 2, h * rows))
for k, im in enumerate(ims):
    sheet.paste(im.resize((w, h)), ((k % 2) * w, (k // 2) * h))
import os
os.makedirs(os.path.dirname(out), exist_ok=True)
sheet.save(out)
print(out, len(ims))
