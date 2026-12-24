"""Gera static/natal/natal-2027.mp4 (+ capa e imagem do link). Precisa de playwright, numpy, pillow e ffmpeg.
Uso: python ferramentas/natal-video/gerar.py            (tudo)
     python ferramentas/natal-video/gerar.py folha.jpg  (só uma folha de quadros para conferir)"""
import base64, io, pathlib, subprocess, sys, tempfile
from PIL import Image
from playwright.sync_api import sync_playwright
AQUI = pathlib.Path(__file__).parent; SAIDA = AQUI.parents[1] / "static/natal"; FPS = 30; DUR = 24
with sync_playwright() as p:
    nav = p.chromium.launch(); pg = nav.new_page(); pg.goto((AQUI/"cena.html").as_uri())
    q = lambda t: base64.b64decode(pg.evaluate("t=>{desenhar(t);return c.toDataURL('image/jpeg',.94).slice(23)}", t))
    if len(sys.argv) > 1:
        ts = [1, 3, 5.4, 6.7, 8, 9.9, 12, 14, 16, 18.6, 20.7, 23]
        f = Image.new("RGB", (6*300, 2*534))
        for i, t in enumerate(ts): f.paste(Image.open(io.BytesIO(q(t))).resize((300, 533)), (i%6*300, i//6*534))
        f.save(sys.argv[1]); sys.exit()
    tmp = pathlib.Path(tempfile.mkdtemp())
    ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg","-framerate",str(FPS),"-i","-","-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p","-c:v","libx264","-preset","medium","-crf","24","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",str(tmp/"v.mp4")], stdin=subprocess.PIPE)
    for i in range(FPS*DUR): ff.stdin.write(q(i/FPS))
    ff.stdin.close(); assert ff.wait() == 0
    capa = Image.open(io.BytesIO(q(11.5))); capa.save(SAIDA/"capa.jpg", quality=84)
    capa.crop((0, 700, 720, 1078)).resize((1200, 630), Image.LANCZOS).save(SAIDA/"link.jpg", quality=86)
    subprocess.run([sys.executable, AQUI/"musica.py", tmp/"m.wav"], check=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",tmp/"v.mp4","-i",tmp/"m.wav","-c:v","copy","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",SAIDA/"natal-2027.mp4"], check=True)
