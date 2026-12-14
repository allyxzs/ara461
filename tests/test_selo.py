import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

RAIZ = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))

from selo.core import (  # noqa: E402
    Dependencia, Projeto, auditar, categoria, eh_dupla, escanear,
    identificar_texto_licenca, normalizar, parse_cargo_lock,
    parse_cargo_toml, parse_composer_json, parse_composer_lock,
    parse_gemfile_lock, parse_go_mod, parse_package_json,
    parse_package_lock, parse_pyproject, parse_requirements,
    relatorio_demo)
from selo.grafico import gerar_svg  # noqa: E402
from selo.report import formatar  # noqa: E402
from selo.server import criar_servidor  # noqa: E402
from selo.web import pagina  # noqa: E402


def projeto(deps, licenca="MIT", **kw):
    base = dict(nome="teste", licenca=licenca, tem_license=True,
                licenca_do_arquivo=licenca, tem_notice=True)
    base.update(kw)
    return Projeto(dependencias=deps, **base)


class TestClassificacao(unittest.TestCase):
    def test_permissivas(self):
        for lic in ("MIT", "Apache-2.0", "BSD-3-Clause", "ISC", "Zlib"):
            self.assertEqual(categoria(lic), "permissiva", lic)

    def test_copyleft_forte(self):
        for lic in ("GPL-3.0-only", "GPL-2.0-or-later", "AGPL-3.0-only"):
            self.assertEqual(categoria(lic), "copyleft-forte", lic)

    def test_copyleft_fraco(self):
        for lic in ("LGPL-2.1-only", "MPL-2.0", "EPL-2.0"):
            self.assertEqual(categoria(lic), "copyleft-fraco", lic)

    def test_ausente_e_desconhecida(self):
        self.assertEqual(categoria(""), "ausente")
        self.assertEqual(categoria("UNLICENSED"), "ausente")
        self.assertEqual(categoria("Licenca-Exotica-1.0"), "desconhecida")

    def test_aliases(self):
        self.assertEqual(normalizar("Apache 2.0"), "APACHE-2.0")
        self.assertEqual(normalizar("GPLv3"), "GPL-3.0-ONLY")
        self.assertEqual(categoria("MIT License"), "permissiva")

    def test_dupla(self):
        self.assertTrue(eh_dupla("MIT OR Apache-2.0"))
        self.assertTrue(eh_dupla("(MIT AND GPL-2.0-only)"))
        self.assertFalse(eh_dupla("MIT"))


class TestVereditos(unittest.TestCase):
    def veredito(self, licenca_dep, **kw):
        rel = auditar(projeto([Dependencia("x", "1", licenca_dep)], **kw))
        return rel["dependencias"][0]["veredito"]

    def test_mit_aprovado(self):
        self.assertEqual(self.veredito("MIT"), "aprovado")

    def test_gpl_em_projeto_mit_impedido(self):
        self.assertEqual(self.veredito("GPL-3.0-only"), "impedido")

    def test_gpl_em_projeto_gpl_revisar(self):
        self.assertEqual(self.veredito("GPL-3.0-only",
                                       licenca="GPL-3.0-only"), "revisar")

    def test_lgpl_revisar(self):
        self.assertEqual(self.veredito("LGPL-2.1-only"), "revisar")

    def test_sem_licenca_impedido(self):
        self.assertEqual(self.veredito(""), "impedido")

    def test_dupla_or_permissiva_aprovado(self):
        self.assertEqual(self.veredito("MIT OR GPL-3.0-only"), "aprovado")

    def test_dupla_and_copyleft_impedido(self):
        self.assertEqual(self.veredito("MIT AND GPL-3.0-only"), "impedido")

    def test_apache_sem_notice_revisar(self):
        self.assertEqual(self.veredito("Apache-2.0", tem_notice=False),
                         "revisar")

    def test_apache_com_notice_aprovado(self):
        self.assertEqual(self.veredito("Apache-2.0"), "aprovado")

    def test_desconhecida_revisar(self):
        self.assertEqual(self.veredito("Exotica-9"), "revisar")

    def test_proprietaria_impedido(self):
        self.assertEqual(self.veredito("Proprietary"), "impedido")


class TestDemo(unittest.TestCase):
    def test_ancoras(self):
        rel = relatorio_demo()
        self.assertEqual(rel["total"], 7)
        self.assertEqual(rel["contagem"],
                         {"aprovado": 4, "revisar": 1, "impedido": 2})
        self.assertEqual(rel["nota"], 65)
        self.assertEqual(rel["risco"], "alto")
        self.assertEqual(rel["projeto"]["licenca"], "MIT")

    def test_demo_deterministica(self):
        self.assertEqual(relatorio_demo(), relatorio_demo())
        self.assertEqual(formatar(relatorio_demo()),
                         formatar(relatorio_demo()))

    def test_relatorio_texto(self):
        texto = formatar(relatorio_demo())
        self.assertIn("motor-copyleft", texto)
        self.assertIn("IMPEDIDO", texto)
        self.assertIn("não é aconselhamento jurídico", texto)


class TestAchadosProjeto(unittest.TestCase):
    def test_license_ausente(self):
        rel = auditar(projeto([], tem_license=False, licenca_do_arquivo=""))
        tipos = [a["tipo"] for a in rel["achados"]]
        self.assertIn("license-ausente", tipos)

    def test_license_divergente(self):
        rel = auditar(projeto([], licenca_do_arquivo="GPL-3.0-only"))
        tipos = [a["tipo"] for a in rel["achados"]]
        self.assertIn("license-divergente", tipos)

    def test_projeto_sem_licenca(self):
        rel = auditar(projeto([], licenca="", licenca_do_arquivo=""))
        self.assertIn("projeto-sem-licenca",
                      [a["tipo"] for a in rel["achados"]])

    def test_notice_ausente(self):
        rel = auditar(projeto([Dependencia("x", "1", "Apache-2.0")],
                              tem_notice=False))
        self.assertIn("notice-ausente", [a["tipo"] for a in rel["achados"]])

    def test_tudo_limpo_nota_100(self):
        rel = auditar(projeto([Dependencia("x", "1", "MIT")]))
        self.assertEqual(rel["nota"], 100)
        self.assertEqual(rel["risco"], "baixo")
        self.assertEqual(rel["achados"], [])


class TestParsers(unittest.TestCase):
    def test_package_json(self):
        nome, lic, deps = parse_package_json(json.dumps({
            "name": "loja", "license": "MIT",
            "dependencies": {"react": "^18.0.0"}}))
        self.assertEqual((nome, lic), ("loja", "MIT"))
        self.assertEqual(deps[0].nome, "react")
        self.assertEqual(deps[0].versao, "18.0.0")

    def test_package_lock_com_licencas(self):
        deps = parse_package_lock(json.dumps({"packages": {
            "": {"name": "loja"},
            "node_modules/react": {"version": "18.3.1", "license": "MIT"},
            "node_modules/a/node_modules/b": {"version": "1",
                                              "license": "ISC"}}}))
        self.assertEqual({d.nome: d.licenca for d in deps},
                         {"react": "MIT", "b": "ISC"})

    def test_requirements(self):
        deps = parse_requirements("requests==2.32.0\n# comentário\n"
                                  "flask>=3.0\n-r outro.txt\n")
        self.assertEqual([d.nome for d in deps], ["requests", "flask"])

    def test_pyproject(self):
        nome, lic, deps = parse_pyproject(
            '[project]\nname="api"\nlicense={text="Apache-2.0"}\n'
            'dependencies=["httpx>=0.27"]\n')
        self.assertEqual((nome, lic), ("api", "Apache-2.0"))
        self.assertEqual(deps[0].nome, "httpx")

    def test_go_mod(self):
        nome, deps = parse_go_mod(
            "module exemplo.com/api\n\ngo 1.22\n\nrequire (\n"
            "\tgithub.com/x/y v1.2.3\n)\nrequire github.com/a/b v0.1.0\n")
        self.assertEqual(nome, "exemplo.com/api")
        self.assertEqual(len(deps), 2)

    def test_cargo(self):
        nome, lic, deps = parse_cargo_toml(
            '[package]\nname="ferramenta"\nlicense="MIT OR Apache-2.0"\n'
            '[dependencies]\nserde={version="1.0"}\n')
        self.assertEqual(lic, "MIT OR Apache-2.0")
        self.assertEqual(deps[0].nome, "serde")
        lock = parse_cargo_lock(
            '[[package]]\nname="serde"\nversion="1.0.0"\n')
        self.assertEqual(lock[0].versao, "1.0.0")

    def test_gemfile_lock(self):
        deps = parse_gemfile_lock(
            "GEM\n  specs:\n    rake (13.0.0)\n    json (2.6.0)\n\n"
            "PLATFORMS\n  ruby\n")
        self.assertEqual([d.nome for d in deps], ["rake", "json"])

    def test_composer(self):
        nome, lic, deps = parse_composer_json(json.dumps({
            "name": "loja/api", "license": "MIT",
            "require": {"php": ">=8.1", "monolog/monolog": "^3.0"}}))
        self.assertEqual(lic, "MIT")
        self.assertEqual([d.nome for d in deps], ["monolog/monolog"])
        lock = parse_composer_lock(json.dumps({"packages": [
            {"name": "monolog/monolog", "version": "3.5.0",
             "license": ["MIT"]}]}))
        self.assertEqual(lock[0].licenca, "MIT")

    def test_identificar_texto(self):
        self.assertEqual(identificar_texto_licenca(
            "Permission is hereby granted, free of charge, to any person"),
            "MIT")
        self.assertEqual(identificar_texto_licenca(
            "Apache License\nVersion 2.0, January 2004"), "Apache-2.0")
        self.assertEqual(identificar_texto_licenca("texto qualquer"), "")


class TestScan(unittest.TestCase):
    def test_scan_exemplo_bate_demo(self):
        rel = auditar(escanear(os.path.join(RAIZ, "exemplo")))
        self.assertEqual(rel["total"], 7)
        self.assertEqual(rel["contagem"],
                         {"aprovado": 4, "revisar": 1, "impedido": 2})
        self.assertEqual(rel["nota"], 65)

    def test_scan_temporario(self):
        with tempfile.TemporaryDirectory(prefix="ara461-") as pasta:
            with open(os.path.join(pasta, "package.json"), "w") as f:
                json.dump({"name": "x", "license": "MIT",
                           "dependencies": {"a": "1"}}, f)
            rel = auditar(escanear(pasta))
            tipos = [a["tipo"] for a in rel["achados"]]
            self.assertIn("license-ausente", tipos)
            self.assertEqual(rel["dependencias"][0]["veredito"], "impedido")


class TestGraficoEPagina(unittest.TestCase):
    def test_grafico_byte_a_byte(self):
        with open(os.path.join(RAIZ, "assets", "grafico.svg"),
                  encoding="utf-8") as f:
            self.assertEqual(f.read(), gerar_svg())

    def test_grafico_newline_final(self):
        self.assertTrue(gerar_svg().endswith("\n"))

    def test_pagina_cartorio(self):
        html = pagina(relatorio_demo())
        for trecho in ("Livro de Registro", "APROVADO", "IMPEDIDO",
                       "data-filtro", "selo", "Cada licença, com seu selo"):
            self.assertIn(trecho, html)
        self.assertNotIn("http://", html.replace("http://127.0.0.1", ""))
        self.assertNotIn("https://", html)


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, rota, dados=None, metodo=None):
        url = f"http://127.0.0.1:{self.porta}{rota}"
        corpo = None
        cabecalhos = {}
        if dados is not None:
            corpo = dados if isinstance(dados, bytes) else json.dumps(
                dados).encode()
            cabecalhos["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=corpo, headers=cabecalhos,
                                     method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()

    def test_raiz_200(self):
        codigo, corpo = self.pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn("Livro de Registro", corpo)

    def test_demo_200(self):
        codigo, corpo = self.pedir("/api/demo")
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo)["nota"], 65)

    def test_saude_200(self):
        codigo, corpo = self.pedir("/api/saude")
        self.assertEqual(json.loads(corpo)["agente"], "ara461")

    def test_auditar_200(self):
        codigo, corpo = self.pedir("/api/auditar", {
            "projeto": {"nome": "x", "licenca": "MIT",
                        "tem_license": True, "tem_notice": True},
            "dependencias": [{"nome": "a", "licenca": "GPL-3.0-only"}]})
        self.assertEqual(codigo, 200)
        rel = json.loads(corpo)
        self.assertEqual(rel["dependencias"][0]["veredito"], "impedido")

    def test_auditar_400(self):
        codigo, _ = self.pedir("/api/auditar", b"{quebrado")
        self.assertEqual(codigo, 400)
        codigo, _ = self.pedir("/api/auditar", {"nada": 1})
        self.assertEqual(codigo, 400)

    def test_404(self):
        codigo, _ = self.pedir("/api/inexistente")
        self.assertEqual(codigo, 404)

    def test_405(self):
        codigo, _ = self.pedir("/api/demo", metodo="DELETE")
        self.assertEqual(codigo, 405)


if __name__ == "__main__":
    unittest.main()
