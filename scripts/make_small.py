import io, os, re
from PIL import Image
BASE=os.getcwd(); IMG=os.path.join(BASE,"img"); OUT=os.path.join(IMG,"sm"); os.makedirs(OUT,exist_ok=True)
html=io.open("index.html",encoding="utf-8").read()
names=sorted(set(re.findall(r'<a class="tile"[^>]*>\s*<img src="img/([^"]+)"', html)))
print("tiles:",len(names))
total=0
for n in names:
    src=os.path.join(IMG,n); dst=os.path.join(OUT,n)
    im=Image.open(src).convert("RGB")
    im=im.resize((450,563), Image.LANCZOS)
    im.save(dst,"WEBP",quality=80,method=6)
    total+=os.path.getsize(dst)
print("total KB:",round(total/1024,1))
