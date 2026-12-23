# Regenerates assets/3d from the prints. Needs: npm install (in this folder), pillow, playwright.
# Run from anywhere: python3 tools/render3d/render.py
import base64, io, os, sys, subprocess, time
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
OUT=os.path.join(ROOT,"assets","3d"); os.makedirs(OUT, exist_ok=True)
P="/prints%20dos%20projetos%20principais/"
srv=subprocess.Popen([sys.executable,"-m","http.server","8811"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=ROOT); time.sleep(1)
def save(imgs, names, maxw, maxh):
    # same crop for every frame, so the rotating screens stay aligned
    bb=[i.getchannel("A").point(lambda a:255 if a>3 else 0).getbbox() for i in imgs]
    u=(min(b[0] for b in bb),min(b[1] for b in bb),max(b[2] for b in bb),max(b[3] for b in bb))
    for im,n in zip(imgs,names):
        c=im.crop(u); c.thumbnail((maxw,maxh),Image.LANCZOS); c.save(f"{OUT}/{n}.webp",quality=90,method=6)
        print(n,c.size,os.path.getsize(f"{OUT}/{n}.webp")//1024,"KB")
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        pg=b.new_page(); pg.on("pageerror",lambda e:print("ERR",e)); pg.on("console",lambda m: m.type=="error" and print("CONSOLE",m.text))
        pg.goto("http://localhost:8811/tools/render3d/render.html"); pg.wait_for_function("window.ready===true",timeout=60000)
        def shot(kind,files,elev,dist):
            url=pg.evaluate("([k,f,e,d])=>window.render(k,f,e,d)",[kind,files,elev,dist])
            return Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))).convert("RGBA")
        save([shot("phone",[P+f"mobile/leitor%20{i}.jpeg"],.06,52) for i in range(1,5)],[f"leitor-{i}" for i in range(1,5)],800,1300)
        save([shot("duo",[P+"break%20fruit%202.png",P+"mobile/break%20fruit%202.jpeg"],.14,72)],["breakfruit"],1500,1200)
        save([shot("monitor",[P+"2048%20impact%20edition.png"],.14,66)],["2048"],1500,1200)
        b.close()
finally:
    srv.terminate()
