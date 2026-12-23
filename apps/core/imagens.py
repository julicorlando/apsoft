"""Tratamento de imagens enviadas pelo painel."""
from collections import deque
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageChops, ImageFilter, ImageOps


def _dist(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2]))


def remover_fundo(img: Image.Image, tolerancia=38, areas_internas=True) -> Image.Image:
    """Deixa transparente o fundo liso de uma logo.

    Pega a cor das bordas da imagem e apaga, a partir das bordas, os pixels
    parecidos com ela (flood fill). Assim o fundo some, mas áreas internas da
    logo com a mesma cor (ex.: o miolo branco de uma letra) são preservadas
    quando não encostam na borda. As bordas recebem uma suavização leve.
    """
    img = ImageOps.exif_transpose(img).convert("RGBA")
    # trabalha numa versão de até 900px para ser rápido
    img.thumbnail((900, 900), Image.LANCZOS)
    w, h = img.size
    px = img.load()

    # já tem transparência de verdade? só recorta
    alphas = [px[x, y][3] for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    if min(alphas) < 20:
        return recortar(img)

    bordas = [px[x, 0] for x in range(0, w, max(1, w // 40))] + [px[x, h - 1] for x in range(0, w, max(1, w // 40))] + \
             [px[0, y] for y in range(0, h, max(1, h // 40))] + [px[w - 1, y] for y in range(0, h, max(1, h // 40))]
    # cor de fundo = mediana das bordas
    fundo = tuple(sorted(c[i] for c in bordas)[len(bordas) // 2] for i in range(3))

    mascara = Image.new("L", (w, h), 255)
    m = mascara.load()
    visitado = bytearray(w * h)
    fila = deque()
    for x in range(w):
        fila.append((x, 0)); fila.append((x, h - 1))
    for y in range(h):
        fila.append((0, y)); fila.append((w - 1, y))
    while fila:
        x, y = fila.popleft()
        i = y * w + x
        if visitado[i]:
            continue
        visitado[i] = 1
        d = _dist(px[x, y], fundo)
        if d > tolerancia:
            continue
        # quanto mais perto da cor do fundo, mais transparente
        m[x, y] = 0 if d < tolerancia * 0.55 else int(255 * (d - tolerancia * 0.55) / (tolerancia * 0.45))
        if x > 0: fila.append((x - 1, y))
        if x < w - 1: fila.append((x + 1, y))
        if y > 0: fila.append((x, y - 1))
        if y < h - 1: fila.append((x, y + 1))

    if areas_internas:
        # também limpa "buracos" (miolo de letras, anéis) com a cor do fundo
        lim = tolerancia * 0.7
        for y in range(h):
            for x in range(w):
                if not visitado[y * w + x]:
                    d = _dist(px[x, y], fundo)
                    if d <= lim:
                        m[x, y] = 0 if d < lim * 0.6 else int(255 * (d - lim * 0.6) / (lim * 0.4))
    mascara = mascara.filter(ImageFilter.GaussianBlur(0.6))
    img.putalpha(ImageChops.darker(mascara, img.split()[3]))
    return recortar(img)


def recortar(img: Image.Image, margem=6) -> Image.Image:
    bbox = img.split()[3].point(lambda v: 255 if v > 12 else 0).getbbox()
    if not bbox:
        return img
    l, t, r, b = bbox
    return img.crop((max(0, l - margem), max(0, t - margem), min(img.width, r + margem), min(img.height, b + margem)))


def para_png(img: Image.Image, nome: str, max_lado=800) -> ContentFile:
    img = img.copy()
    img.thumbnail((max_lado, max_lado), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, "PNG")
    return ContentFile(buf.getvalue(), name=nome)


def para_webp(arquivo, nome: str, tamanho=(800, 500), cortar=True) -> ContentFile:
    img = ImageOps.exif_transpose(Image.open(arquivo)).convert("RGB")
    if cortar:
        img = ImageOps.fit(img, tamanho, Image.LANCZOS, centering=(0.5, 0.0))
    else:
        img.thumbnail(tamanho, Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, "WEBP", quality=84)
    return ContentFile(buf.getvalue(), name=nome)


def logo_eh_clara(img: Image.Image) -> bool:
    """True se a parte visível da logo é clara (precisa de fundo escuro)."""
    img = img.convert("RGBA")
    img.thumbnail((200, 200))
    soma = n = 0
    for r, g, b, a in img.getdata():
        if a > 128:
            soma += 0.299 * r + 0.587 * g + 0.114 * b
            n += 1
    return n > 0 and soma / n > 185
