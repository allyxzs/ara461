"""Servidor local 127.0.0.1:4610 com API JSON."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import Dependencia, Projeto, auditar, relatorio_demo
from .web import pagina

PORTA = 4610


def _projeto_de_json(dados):
    if not isinstance(dados, dict):
        raise ValueError("corpo deve ser um objeto JSON")
    proj = dados.get("projeto") or {}
    deps_brutas = dados.get("dependencias")
    if not isinstance(proj, dict) or not isinstance(deps_brutas, list):
        raise ValueError("esperado {projeto:{...}, dependencias:[...]}")
    deps = []
    for item in deps_brutas:
        if not isinstance(item, dict) or not item.get("nome"):
            raise ValueError("cada dependência precisa de nome")
        deps.append(Dependencia(
            nome=str(item["nome"]), versao=str(item.get("versao", "")),
            licenca=str(item.get("licenca", "") or ""),
            ecossistema=str(item.get("ecossistema", "")),
            fonte="api"))
    return Projeto(
        nome=str(proj.get("nome", "projeto")),
        licenca=str(proj.get("licenca", "") or ""),
        tem_license=bool(proj.get("tem_license", False)),
        licenca_do_arquivo=str(proj.get("licenca_do_arquivo", "") or ""),
        tem_notice=bool(proj.get("tem_notice", False)),
        dependencias=deps)


class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
        dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _json(self, codigo, obj):
        self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        rota = self.path.split("?")[0]
        if rota == "/":
            self._enviar(200, pagina(relatorio_demo()),
                         "text/html; charset=utf-8")
        elif rota == "/api/demo":
            self._json(200, relatorio_demo())
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "agente": "ara461",
                             "nome": "Selo", "porta": PORTA})
        else:
            self._json(404, {"erro": "rota não encontrada", "rota": rota})

    def do_POST(self):
        rota = self.path.split("?")[0]
        if rota != "/api/auditar":
            self._json(404, {"erro": "rota não encontrada", "rota": rota})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            bruto = self.rfile.read(tamanho) if tamanho else b""
            dados = json.loads(bruto.decode("utf-8"))
            relatorio = auditar(_projeto_de_json(dados))
        except (ValueError, UnicodeDecodeError) as exc:
            self._json(400, {"erro": str(exc)})
            return
        self._json(200, relatorio)

    def _metodo_nao_permitido(self):
        self._json(405, {"erro": "método não permitido",
                         "metodo": self.command})

    do_PUT = _metodo_nao_permitido
    do_DELETE = _metodo_nao_permitido
    do_PATCH = _metodo_nao_permitido


def criar_servidor(porta=PORTA):
    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def servir(porta=PORTA):
    servidor = criar_servidor(porta)
    print(f"ARA 461 Selo em http://127.0.0.1:{porta} (Ctrl+C para fechar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
