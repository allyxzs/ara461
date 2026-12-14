"""CLI do ARA 461 — Selo."""
import json
import os
import sys

from .core import auditar, escanear, relatorio_demo
from .grafico import gerar_svg
from .report import formatar
from .server import PORTA, servir

AJUDA = """ARA 461 — Selo · Cada licença, com seu selo
Auditor local de licenças de dependências (sem rede, sem executar código).

Uso: bin/ara461 <comando> [opções]

Comandos:
  demo                 auditoria do exemplo embutido (determinística)
  scan [caminho]       audita um diretório local (padrão: .)
    --json             relatório em JSON
    --licenca SPDX     força a licença declarada do projeto
  serve [--porta N]    livro de registro web em 127.0.0.1:4610
  grafico [arquivo]    gera assets/grafico.svg (ou o arquivo dado)
  help                 esta ajuda (aceita --help)
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "--help", "-h"):
        print(AJUDA)
        return 0
    comando, resto = argv[0], argv[1:]
    if comando == "demo":
        if "--json" in resto:
            print(json.dumps(relatorio_demo(), ensure_ascii=False, indent=2))
        else:
            print(formatar(relatorio_demo()), end="")
        return 0
    if comando == "scan":
        caminho, licenca_forcada, como_json = ".", "", False
        i = 0
        while i < len(resto):
            arg = resto[i]
            if arg == "--json":
                como_json = True
            elif arg == "--licenca" and i + 1 < len(resto):
                i += 1
                licenca_forcada = resto[i]
            elif arg.startswith("-"):
                print(f"opção desconhecida: {arg}", file=sys.stderr)
                return 2
            else:
                caminho = arg
            i += 1
        if not os.path.isdir(caminho):
            print(f"diretório não encontrado: {caminho}", file=sys.stderr)
            return 2
        projeto = escanear(caminho)
        if licenca_forcada:
            projeto.licenca = licenca_forcada
        relatorio = auditar(projeto)
        if como_json:
            print(json.dumps(relatorio, ensure_ascii=False, indent=2))
        else:
            print(formatar(relatorio), end="")
        return 0
    if comando == "serve":
        porta = PORTA
        if "--porta" in resto:
            try:
                porta = int(resto[resto.index("--porta") + 1])
            except (IndexError, ValueError):
                print("porta inválida", file=sys.stderr)
                return 2
        servir(porta)
        return 0
    if comando == "grafico":
        destino = resto[0] if resto else os.path.join(
            os.path.dirname(__file__), "..", "..", "assets", "grafico.svg")
        destino = os.path.normpath(destino)
        os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="\n") as f:
            f.write(gerar_svg())
        print(f"gráfico lavrado em {destino}")
        return 0
    print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
