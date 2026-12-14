"""Gráfico SVG determinístico do livro de registro (gerado pelo Selo)."""
from .core import relatorio_demo

CORES = {"aprovado": "#2e6b34", "revisar": "#b07d10", "impedido": "#a11f1f"}
ROTULOS = {"aprovado": "APROVADO", "revisar": "REVISAR",
           "impedido": "IMPEDIDO"}


def gerar_svg(relatorio=None):
    rel = relatorio or relatorio_demo()
    contagem = rel["contagem"]
    maximo = max(contagem.values()) or 1
    linhas = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="460" '
        'viewBox="0 0 820 460" role="img" '
        'aria-label="Livro de registro de licenças do ARA 461">',
        '<rect width="820" height="460" fill="#f3ead2"/>',
        '<rect x="36" y="28" width="748" height="404" fill="#fbf5df" '
        'stroke="#8a6d3b" stroke-width="2"/>',
        '<line x1="96" y1="28" x2="96" y2="432" stroke="#c0392b" '
        'stroke-width="1.5" opacity="0.55"/>',
    ]
    for i in range(12):
        y = 78 + i * 30
        linhas.append(f'<line x1="36" y1="{y}" x2="784" y2="{y}" '
                      'stroke="#b9c7d6" stroke-width="1"/>')
    linhas.append('<text x="116" y="62" font-family="Georgia, serif" '
                  'font-size="26" fill="#243447">Livro de Registro — '
                  'ARA 461 Selo</text>')
    linhas.append(f'<text x="116" y="88" font-family="Georgia, serif" '
                  f'font-size="15" fill="#5a4a2a">projeto '
                  f'{rel["projeto"]["nome"]} · licença '
                  f'{rel["projeto"]["licenca"]} · nota {rel["nota"]}/100 · '
                  f'risco {rel["risco"]}</text>')
    y = 140
    for chave in ("aprovado", "revisar", "impedido"):
        valor = contagem[chave]
        largura = int(430 * valor / maximo)
        linhas.append(f'<text x="116" y="{y + 22}" '
                      'font-family="Georgia, serif" font-size="16" '
                      f'fill="#243447">{ROTULOS[chave]}</text>')
        linhas.append(f'<rect x="250" y="{y}" width="{largura}" height="30" '
                      f'fill="{CORES[chave]}" opacity="0.85"/>')
        linhas.append(f'<text x="{262 + largura}" y="{y + 22}" '
                      'font-family="Georgia, serif" font-size="17" '
                      f'fill="#243447">{valor}</text>')
        y += 62
    # selo de cera desenhado à mão (círculos irregulares sobrepostos)
    linhas.append('<g transform="translate(668 352)">')
    for dx, dy, r in ((0, 0, 46), (-30, 18, 22), (30, 16, 24),
                      (-24, -24, 20), (26, -22, 21), (0, 34, 22)):
        linhas.append(f'<circle cx="{dx}" cy="{dy}" r="{r}" '
                      'fill="#9e1b1b" opacity="0.92"/>')
    linhas.append('<circle r="34" fill="none" stroke="#d98a8a" '
                  'stroke-width="2" stroke-dasharray="4 3"/>')
    linhas.append('<text y="7" text-anchor="middle" '
                  'font-family="Georgia, serif" font-size="19" '
                  'fill="#f6d9d9">461</text></g>')
    linhas.append('<text x="116" y="412" font-family="Georgia, serif" '
                  'font-size="14" font-style="italic" fill="#5a4a2a">'
                  'Cada licença, com seu selo.</text>')
    linhas.append('</svg>')
    return "\n".join(linhas) + "\n"
