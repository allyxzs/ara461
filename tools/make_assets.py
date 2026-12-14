#!/usr/bin/env python3
"""Gera assets/demo.gif e assets/print.png (820×460) da saída real da demo."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from selo.core import relatorio_demo  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
CORES = {"aprovado": (46, 107, 52), "revisar": (154, 106, 8),
         "impedido": (161, 31, 31)}
CARIMBO = {"aprovado": "APROVADO", "revisar": "REVISAR",
           "impedido": "IMPEDIDO"}


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        for pasta in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts"):
            caminho = os.path.join(pasta, nome)
            if os.path.exists(caminho):
                return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def selo_cera(img, centro, raio, angulo=0):
    camada = Image.new("RGBA", (raio * 4, raio * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    c = raio * 2
    for dx, dy, r in ((0, 0, raio), (-raio * .62, raio * .4, raio * .44),
                      (raio * .62, raio * .36, raio * .48),
                      (-raio * .5, -raio * .52, raio * .4),
                      (raio * .54, -raio * .48, raio * .42)):
        d.ellipse([c + dx - r, c + dy - r, c + dx + r, c + dy + r],
                  fill=(158, 27, 27, 235))
    d.ellipse([c - raio * .72, c - raio * .72, c + raio * .72,
               c + raio * .72], outline=(217, 138, 138, 255), width=2)
    d.text((c, c), "461", font=fonte(int(raio * .62), True),
           fill=(246, 217, 217, 255), anchor="mm")
    camada = camada.rotate(angulo, resample=Image.BICUBIC, expand=False)
    img.paste(camada, (centro[0] - c, centro[1] - c), camada)


def quadro(rel, visiveis, angulo_selo=0):
    img = Image.new("RGB", (820, 460), (74, 54, 32))
    d = ImageDraw.Draw(img)
    d.rectangle([36, 22, 784, 438], fill=(251, 245, 223),
                outline=(138, 109, 59), width=3)
    for y in range(96, 430, 30):
        d.line([36, y, 784, y], fill=(185, 199, 214))
    d.line([92, 22, 92, 438], fill=(192, 57, 43), width=2)
    d.polygon([(700, 14), (728, 14), (728, 118), (714, 102), (700, 118)],
              fill=(125, 31, 45))
    d.text((112, 38), "Livro de Registro de Licenças",
           font=fonte(29, True), fill=(29, 53, 87))
    d.text((112, 72), "ARA 461 — Selo · Cada licença, com seu selo.",
           font=fonte(16), fill=(90, 74, 42))
    y = 104
    for i, dep in enumerate(rel["dependencias"][:visiveis], 1):
        d.text((48, y), f"fl.{i:02d}", font=fonte(13), fill=(122, 92, 34))
        lic = dep["licenca"] or "(sem licença)"
        d.text((112, y), f"{dep['nome']}@{dep['versao']} — {lic}",
               font=fonte(17, True), fill=(29, 53, 87))
        cor = CORES[dep["veredito"]]
        rotulo = CARIMBO[dep["veredito"]]
        largura = d.textlength(rotulo, font=fonte(15, True)) + 22
        carimbo = Image.new("RGBA", (int(largura) + 8, 38), (0, 0, 0, 0))
        cd = ImageDraw.Draw(carimbo)
        cd.rounded_rectangle([3, 3, largura, 34], radius=4,
                             outline=cor + (225,), width=3)
        cd.text((largura / 2, 19), rotulo, font=fonte(15, True),
                fill=cor + (225,), anchor="mm")
        inclinacao = {"aprovado": 5, "revisar": -4, "impedido": 8}[
            dep["veredito"]]
        carimbo = carimbo.rotate(inclinacao, resample=Image.BICUBIC,
                                 expand=True)
        img.paste(carimbo, (692 - carimbo.width, y - 6), carimbo)
        d = ImageDraw.Draw(img)
        y += 38
    if visiveis >= len(rel["dependencias"]):
        d.text((112, 386),
               f"Nota {rel['nota']}/100 · risco {rel['risco']} · "
               f"{rel['contagem']['aprovado']} aprovadas, "
               f"{rel['contagem']['revisar']} a revisar, "
               f"{rel['contagem']['impedido']} impedidas.",
               font=fonte(16, True), fill=(29, 53, 87))
    selo_cera(img, (726, 392), 34, angulo_selo)
    return img


def main():
    rel = relatorio_demo()
    quadros = [quadro(rel, n, angulo_selo=n * 6)
               for n in range(1, len(rel["dependencias"]) + 1)]
    quadros += [quadro(rel, len(rel["dependencias"]), angulo_selo=a)
                for a in (48, 60, 72)]
    destino_gif = os.path.join(RAIZ, "assets", "demo.gif")
    destino_png = os.path.join(RAIZ, "assets", "print.png")
    quadros[0].save(destino_gif, save_all=True, append_images=quadros[1:],
                    duration=650, loop=0)
    quadros[-1].save(destino_png)
    print(f"lavrados {destino_gif} e {destino_png} "
          f"({len(quadros)} quadros, 820×460)")


if __name__ == "__main__":
    main()
