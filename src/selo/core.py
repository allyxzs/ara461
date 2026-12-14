"""ARA 461 — Selo: auditor local de licenças de dependências.

Lê apenas texto local (manifests, lockfiles, LICENSE/NOTICE).
Nunca acessa rede e nunca executa código auditado.
"""
from __future__ import annotations

import json
import os
import re
import tomllib
from dataclasses import dataclass, field

PERMISSIVAS = {
    "MIT", "MIT-0", "APACHE-2.0", "BSD-2-CLAUSE", "BSD-3-CLAUSE", "BSD",
    "ISC", "ZLIB", "UNLICENSE", "CC0-1.0", "BSL-1.0", "0BSD", "WTFPL",
    "PYTHON-2.0", "PSF-2.0", "ARTISTIC-2.0",
}
COPYLEFT_FORTE = {
    "GPL-2.0", "GPL-2.0-ONLY", "GPL-2.0-OR-LATER", "GPL-3.0",
    "GPL-3.0-ONLY", "GPL-3.0-OR-LATER", "GPL", "AGPL-3.0",
    "AGPL-3.0-ONLY", "AGPL-3.0-OR-LATER", "AGPL", "SSPL-1.0",
    "GPL-2.0+", "GPL-3.0+", "AGPL-3.0+",
}
COPYLEFT_FRACO = {
    "LGPL-2.0", "LGPL-2.0-ONLY", "LGPL-2.0-OR-LATER", "LGPL-2.1", "LGPL-2.1-ONLY",
    "LGPL-2.1-OR-LATER", "LGPL-3.0", "LGPL-3.0-ONLY",
    "LGPL-3.0-OR-LATER", "LGPL", "MPL-1.1", "MPL-2.0", "MPL",
    "EPL-1.0", "EPL-2.0", "EPL", "EUPL-1.2", "CDDL-1.0",
}
ALIASES = {
    "APACHE 2.0": "APACHE-2.0", "APACHE-2": "APACHE-2.0",
    "APACHE LICENSE 2.0": "APACHE-2.0", "APACHE": "APACHE-2.0",
    "MIT LICENSE": "MIT", "THE MIT LICENSE": "MIT",
    "BSD-3": "BSD-3-CLAUSE", "BSD-2": "BSD-2-CLAUSE",
    "GPLV3": "GPL-3.0-ONLY", "GPLV2": "GPL-2.0-ONLY",
    "GPL-3": "GPL-3.0-ONLY", "GPL-2": "GPL-2.0-ONLY",
    "LGPLV3": "LGPL-3.0-ONLY", "AGPLV3": "AGPL-3.0-ONLY",
    "MPLV2": "MPL-2.0", "UNLICENCE": "UNLICENSE",
    "PROPRIETARY": "PROPRIETARIA", "PROPRIETÁRIA": "PROPRIETARIA",
    "COMMERCIAL": "PROPRIETARIA",
}
AUSENTES = {"", "NONE", "UNKNOWN", "DESCONHECIDA", "UNLICENSED",
            "SEE LICENSE IN LICENSE", "SEE LICENSE IN LICENSE.MD"}


def normalizar(expressao):
    """Normaliza uma expressão de licença para tokens SPDX maiúsculos."""
    if expressao is None:
        return ""
    texto = str(expressao).strip().strip(",;")
    if texto.upper() in AUSENTES:
        return ""
    texto = texto.replace("/", " OR ") if re.fullmatch(
        r"[\w.\-]+/[\w.\-]+", texto) else texto
    # OR/AND/WITH só como palavras isoladas: "GPL-2.0-or-later" é um token
    partes = re.split(r"(\(|\)|(?<=\s)OR(?=\s)|(?<=\s)AND(?=\s)"
                      r"|(?<=\s)WITH(?=\s))", texto, flags=re.IGNORECASE)
    saida = []
    for parte in partes:
        p = parte.strip()
        if not p:
            continue
        if p in "()":
            saida.append(p)
        elif p.upper() in ("OR", "AND", "WITH"):
            saida.append(p.upper())
        else:
            chave = p.upper().strip()
            saida.append(ALIASES.get(chave, chave.replace(" ", "-")))
    return " ".join(saida).replace("( ", "(").replace(" )", ")")


def licencas_da_expressao(expressao):
    norm = normalizar(expressao)
    if not norm:
        return []
    tokens = [t for t in re.split(r"[\s()]+", norm)
              if t and t not in ("OR", "AND", "WITH")]
    # remove exceções após WITH já tratadas como token; mantém simples
    return tokens


def categoria(licenca):
    lic = normalizar(licenca)
    if not lic:
        return "ausente"
    if lic == "PROPRIETARIA":
        return "proprietaria"
    if lic in PERMISSIVAS:
        return "permissiva"
    if lic in COPYLEFT_FORTE:
        return "copyleft-forte"
    if lic in COPYLEFT_FRACO:
        return "copyleft-fraco"
    return "desconhecida"


def categorias_da_expressao(expressao):
    return [categoria(l) for l in licencas_da_expressao(expressao)]


def eh_dupla(expressao):
    norm = normalizar(expressao)
    return " OR " in f" {norm} " or " AND " in f" {norm} "


@dataclass
class Dependencia:
    nome: str
    versao: str = ""
    licenca: str = ""
    ecossistema: str = ""
    fonte: str = ""

    def para_dict(self):
        return {"nome": self.nome, "versao": self.versao,
                "licenca": normalizar(self.licenca),
                "ecossistema": self.ecossistema, "fonte": self.fonte}


@dataclass
class Projeto:
    nome: str = "projeto"
    licenca: str = ""
    tem_license: bool = False
    licenca_do_arquivo: str = ""
    tem_notice: bool = False
    dependencias: list = field(default_factory=list)


def _veredito(dep, projeto):
    """Retorna (veredito, motivos) para uma dependência."""
    motivos = []
    cats = categorias_da_expressao(dep.licenca)
    proj_cat = categoria(projeto.licenca)
    if not dep.licenca or not cats or "ausente" in cats:
        return "impedido", ["dependência sem licença declarada"]
    if "proprietaria" in cats:
        return "impedido", ["licença proprietária em dependência"]
    norm = normalizar(dep.licenca)
    if eh_dupla(dep.licenca):
        motivos.append(f"licença dupla ({norm})")
    # OR: basta uma opção permissiva para aprovar
    if " OR " in f" {norm} " and "permissiva" in cats:
        motivos.append("opção permissiva disponível na dupla")
        if "APACHE-2.0" in licencas_da_expressao(dep.licenca) \
                and not projeto.tem_notice:
            motivos.append("Apache-2.0 pede NOTICE e ele está ausente")
            return "revisar", motivos
        return "aprovado", motivos
    if "copyleft-forte" in cats:
        if proj_cat in ("copyleft-forte",):
            motivos.append("copyleft forte compatível com o projeto")
            return "revisar", motivos
        motivos.append(
            f"copyleft forte ({norm}) conflita com projeto "
            f"{normalizar(projeto.licenca) or 'sem licença declarada'}")
        return "impedido", motivos
    if "copyleft-fraco" in cats:
        motivos.append(f"copyleft fraco ({norm}): conferir vínculo e avisos")
        return "revisar", motivos
    if "desconhecida" in cats:
        motivos.append(f"licença não reconhecida: {norm}")
        return "revisar", motivos
    if "APACHE-2.0" in licencas_da_expressao(dep.licenca) \
            and not projeto.tem_notice:
        motivos.append("Apache-2.0 pede NOTICE e ele está ausente")
        return "revisar", motivos
    motivos.append("permissiva, sem conflito")
    return "aprovado", motivos


def auditar(projeto):
    """Gera o relatório completo (dict serializável)."""
    achados = []
    if not projeto.licenca:
        achados.append({"tipo": "projeto-sem-licenca", "gravidade": "alta",
                        "detalhe": "manifest do projeto não declara licença"})
    if not projeto.tem_license:
        achados.append({"tipo": "license-ausente", "gravidade": "alta",
                        "detalhe": "arquivo LICENSE ausente na raiz"})
    elif projeto.licenca and projeto.licenca_do_arquivo and \
            normalizar(projeto.licenca) != normalizar(projeto.licenca_do_arquivo):
        achados.append({
            "tipo": "license-divergente", "gravidade": "alta",
            "detalhe": f"manifest diz {normalizar(projeto.licenca)}, "
                       f"arquivo LICENSE parece "
                       f"{normalizar(projeto.licenca_do_arquivo)}"})
    entradas = []
    contagem = {"aprovado": 0, "revisar": 0, "impedido": 0}
    por_categoria = {}
    precisa_notice = False
    for dep in sorted(projeto.dependencias,
                      key=lambda d: (d.ecossistema, d.nome.lower())):
        veredito, motivos = _veredito(dep, projeto)
        contagem[veredito] += 1
        cats = categorias_da_expressao(dep.licenca) or ["ausente"]
        for c in cats:
            por_categoria[c] = por_categoria.get(c, 0) + 1
        if "APACHE-2.0" in licencas_da_expressao(dep.licenca):
            precisa_notice = True
        if veredito == "impedido":
            achados.append({"tipo": "dependencia-impedida",
                            "gravidade": "alta",
                            "detalhe": f"{dep.nome}: {motivos[0]}"})
        elif veredito == "revisar":
            achados.append({"tipo": "dependencia-revisar",
                            "gravidade": "media",
                            "detalhe": f"{dep.nome}: {motivos[-1]}"})
        entradas.append({**dep.para_dict(), "categorias": cats,
                         "dupla": eh_dupla(dep.licenca),
                         "veredito": veredito, "motivos": motivos})
    if precisa_notice and not projeto.tem_notice:
        achados.append({"tipo": "notice-ausente", "gravidade": "media",
                        "detalhe": "há dependência Apache-2.0 e nenhum "
                                   "arquivo NOTICE na raiz"})
    total = len(entradas)
    nota = 100 - 15 * contagem["impedido"] - 5 * contagem["revisar"]
    nota -= 10 * sum(1 for a in achados
                     if a["tipo"] in ("license-ausente",
                                      "license-divergente",
                                      "projeto-sem-licenca"))
    nota = max(0, min(100, nota))
    if contagem["impedido"]:
        risco = "alto"
    elif contagem["revisar"] or achados:
        risco = "medio"
    else:
        risco = "baixo"
    return {
        "projeto": {"nome": projeto.nome,
                    "licenca": normalizar(projeto.licenca),
                    "categoria": categoria(projeto.licenca),
                    "tem_license": projeto.tem_license,
                    "licenca_do_arquivo": normalizar(
                        projeto.licenca_do_arquivo),
                    "tem_notice": projeto.tem_notice},
        "total": total, "contagem": contagem,
        "por_categoria": por_categoria, "nota": nota, "risco": risco,
        "dependencias": entradas, "achados": achados,
    }


# ---------------------------------------------------------------- demo
def projeto_demo():
    deps = [
        Dependencia("react", "18.3.1", "MIT", "npm", "package-lock.json"),
        Dependencia("lodash", "4.17.21", "MIT", "npm", "package-lock.json"),
        Dependencia("typescript", "5.5.4", "Apache-2.0", "npm",
                    "package-lock.json"),
        Dependencia("grafico-duplo", "2.1.0", "MIT OR Apache-2.0", "npm",
                    "package-lock.json"),
        Dependencia("codec-legado", "0.9.3", "LGPL-2.1-only", "npm",
                    "package-lock.json"),
        Dependencia("motor-copyleft", "3.0.0", "GPL-3.0-only", "npm",
                    "package-lock.json"),
        Dependencia("pacote-misterioso", "1.0.0", "", "npm",
                    "package-lock.json"),
    ]
    return Projeto(nome="loja-exemplo", licenca="MIT", tem_license=True,
                   licenca_do_arquivo="MIT", tem_notice=True,
                   dependencias=deps)


def relatorio_demo():
    return auditar(projeto_demo())


# ------------------------------------------------------- identificação
_PADROES_TEXTO = [
    ("AGPL-3.0-only", r"GNU AFFERO GENERAL PUBLIC LICENSE"),
    ("GPL-3.0-only", r"GNU GENERAL PUBLIC LICENSE\s+Version 3"),
    ("GPL-2.0-only", r"GNU GENERAL PUBLIC LICENSE\s+Version 2"),
    ("LGPL-3.0-only", r"GNU LESSER GENERAL PUBLIC LICENSE\s+Version 3"),
    ("LGPL-2.1-only", r"GNU LESSER GENERAL PUBLIC LICENSE\s+Version 2\.1"),
    ("Apache-2.0", r"Apache License\s+Version 2\.0"),
    ("MIT", r"Permission is hereby granted, free of charge"),
    ("BSD-3-Clause", r"Redistribution and use in source and binary forms"),
    ("ISC", r"Permission to use, copy, modify, and/or distribute"),
    ("MPL-2.0", r"Mozilla Public License Version 2\.0"),
    ("EPL-2.0", r"Eclipse Public License - v 2\.0"),
    ("Unlicense", r"This is free and unencumbered software released"),
]


def identificar_texto_licenca(texto):
    for nome, padrao in _PADROES_TEXTO:
        if re.search(padrao, texto or "", re.IGNORECASE):
            if nome == "BSD-3-Clause" and "Neither the name" not in texto:
                return "BSD-2-Clause"
            return nome
    return ""


# ---------------------------------------------------------------- parsers
def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _licenca_json(valor):
    if isinstance(valor, str):
        return valor
    if isinstance(valor, dict):
        return valor.get("type", "") or ""
    if isinstance(valor, list):
        return " OR ".join(_licenca_json(v) for v in valor if _licenca_json(v))
    return ""


def parse_package_json(texto):
    dados = json.loads(texto)
    deps = []
    for campo in ("dependencies", "devDependencies", "peerDependencies"):
        for nome, versao in (dados.get(campo) or {}).items():
            deps.append(Dependencia(nome, str(versao).lstrip("^~>=< "),
                                    "", "npm", "package.json"))
    return dados.get("name", ""), _licenca_json(dados.get("license")), deps


def parse_package_lock(texto):
    dados = json.loads(texto)
    deps = []
    for caminho, info in (dados.get("packages") or {}).items():
        if not caminho or not isinstance(info, dict):
            continue
        nome = caminho.split("node_modules/")[-1]
        deps.append(Dependencia(nome, str(info.get("version", "")),
                                _licenca_json(info.get("license")),
                                "npm", "package-lock.json"))
    if not deps:  # lockfile v1
        for nome, info in (dados.get("dependencies") or {}).items():
            if isinstance(info, dict):
                deps.append(Dependencia(
                    nome, str(info.get("version", "")),
                    _licenca_json(info.get("license")), "npm",
                    "package-lock.json"))
    return deps


def parse_requirements(texto):
    deps = []
    for linha in texto.splitlines():
        linha = linha.split("#")[0].strip()
        if not linha or linha.startswith("-"):
            continue
        m = re.match(r"([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*"
                     r"(?:==|>=|<=|~=|!=|>|<)?\s*([\w.\-+!]*)", linha)
        if m:
            deps.append(Dependencia(m.group(1), m.group(2) or "", "",
                                    "pypi", "requirements.txt"))
    return deps


def parse_pyproject(texto):
    dados = tomllib.loads(texto)
    proj = dados.get("project") or {}
    lic = proj.get("license") or ""
    if isinstance(lic, dict):
        lic = lic.get("text", "") or ""
    deps = []
    for item in proj.get("dependencies") or []:
        m = re.match(r"([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*"
                     r"(?:==|>=|<=|~=|!=|>|<)?\s*([\w.\-+!]*)", str(item))
        if m:
            deps.append(Dependencia(m.group(1), m.group(2) or "", "",
                                    "pypi", "pyproject.toml"))
    poetry = ((dados.get("tool") or {}).get("poetry") or {})
    if not lic:
        lic = poetry.get("license", "") or ""
    return proj.get("name") or poetry.get("name", ""), lic, deps


def parse_go_mod(texto):
    deps, nome = [], ""
    em_bloco = False
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha.startswith("module "):
            nome = linha.split(None, 1)[1].strip()
        elif linha == "require (":
            em_bloco = True
        elif em_bloco and linha == ")":
            em_bloco = False
        elif linha.startswith("require ") or em_bloco:
            partes = linha.replace("require ", "").split()
            if len(partes) >= 2 and not linha.startswith("//"):
                deps.append(Dependencia(partes[0], partes[1], "", "go",
                                        "go.mod"))
    return nome, deps


def parse_cargo_toml(texto):
    dados = tomllib.loads(texto)
    pacote = dados.get("package") or {}
    deps = []
    for campo in ("dependencies", "dev-dependencies", "build-dependencies"):
        for nome, valor in (dados.get(campo) or {}).items():
            versao = valor if isinstance(valor, str) else str(
                (valor or {}).get("version", ""))
            deps.append(Dependencia(nome, versao, "", "crates",
                                    "Cargo.toml"))
    return pacote.get("name", ""), pacote.get("license", "") or "", deps


def parse_cargo_lock(texto):
    dados = tomllib.loads(texto)
    return [Dependencia(p.get("name", ""), str(p.get("version", "")), "",
                        "crates", "Cargo.lock")
            for p in dados.get("package") or [] if p.get("name")]


def parse_gemfile_lock(texto):
    deps, em_specs = [], False
    for linha in texto.splitlines():
        if linha.strip() == "specs:":
            em_specs = True
            continue
        if em_specs:
            m = re.match(r"^    ([A-Za-z0-9_.\-]+) \(([^)]+)\)", linha)
            if m:
                deps.append(Dependencia(m.group(1), m.group(2), "",
                                        "rubygems", "Gemfile.lock"))
            elif linha and not linha.startswith(" "):
                em_specs = False
    return deps


def parse_composer_json(texto):
    dados = json.loads(texto)
    deps = []
    for campo in ("require", "require-dev"):
        for nome, versao in (dados.get(campo) or {}).items():
            if nome == "php" or nome.startswith("ext-"):
                continue
            deps.append(Dependencia(nome, str(versao).lstrip("^~>=< "),
                                    "", "packagist", "composer.json"))
    return dados.get("name", ""), _licenca_json(dados.get("license")), deps


def parse_composer_lock(texto):
    dados = json.loads(texto)
    deps = []
    for campo in ("packages", "packages-dev"):
        for pacote in dados.get(campo) or []:
            if isinstance(pacote, dict) and pacote.get("name"):
                deps.append(Dependencia(
                    pacote["name"], str(pacote.get("version", "")),
                    _licenca_json(pacote.get("license")), "packagist",
                    "composer.lock"))
    return deps


IGNORAR = {".git", "node_modules", "vendor", "target", "__pycache__",
           ".venv", "venv", "build", "dist"}
NOMES_LICENSE = {"license", "license.md", "license.txt", "licence",
                 "licence.md", "copying", "copying.md"}
NOMES_NOTICE = {"notice", "notice.md", "notice.txt"}


def escanear(raiz):
    """Varre um diretório local e monta o Projeto (só leitura de texto)."""
    raiz = os.path.abspath(raiz)
    projeto = Projeto(nome=os.path.basename(raiz) or "projeto")
    por_chave = {}

    def registrar(dep):
        chave = (dep.ecossistema, dep.nome.lower())
        atual = por_chave.get(chave)
        if atual is None:
            por_chave[chave] = dep
        else:
            if not atual.licenca and dep.licenca:
                atual.licenca = dep.licenca
                atual.fonte = dep.fonte
            if not atual.versao and dep.versao:
                atual.versao = dep.versao

    arquivos = []
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s not in IGNORAR]
        profundidade = os.path.relpath(pasta, raiz).count(os.sep)
        if profundidade > 3:
            subpastas[:] = []
            continue
        for nome in nomes:
            arquivos.append(os.path.join(pasta, nome))
    # LICENSE/NOTICE da raiz primeiro
    for caminho in sorted(arquivos):
        nome = os.path.basename(caminho).lower()
        na_raiz = os.path.dirname(caminho) == raiz
        if na_raiz and nome in NOMES_LICENSE:
            projeto.tem_license = True
            projeto.licenca_do_arquivo = identificar_texto_licenca(
                _ler(caminho))
        if na_raiz and nome in NOMES_NOTICE:
            projeto.tem_notice = True
    for caminho in sorted(arquivos):
        nome = os.path.basename(caminho)
        texto = None
        try:
            if nome == "package.json":
                texto = _ler(caminho)
                nome_proj, lic, deps = parse_package_json(texto)
            elif nome == "package-lock.json":
                nome_proj, lic, deps = "", "", parse_package_lock(
                    _ler(caminho))
            elif nome in ("requirements.txt",) or (
                    nome.startswith("requirements") and nome.endswith(".txt")):
                nome_proj, lic, deps = "", "", parse_requirements(
                    _ler(caminho))
            elif nome == "pyproject.toml":
                nome_proj, lic, deps = parse_pyproject(_ler(caminho))
            elif nome == "go.mod":
                nome_proj, deps = parse_go_mod(_ler(caminho))
                lic = ""
            elif nome == "Cargo.toml":
                nome_proj, lic, deps = parse_cargo_toml(_ler(caminho))
            elif nome == "Cargo.lock":
                nome_proj, lic, deps = "", "", parse_cargo_lock(
                    _ler(caminho))
            elif nome == "Gemfile.lock":
                nome_proj, lic, deps = "", "", parse_gemfile_lock(
                    _ler(caminho))
            elif nome == "composer.json":
                nome_proj, lic, deps = parse_composer_json(_ler(caminho))
            elif nome == "composer.lock":
                nome_proj, lic, deps = "", "", parse_composer_lock(
                    _ler(caminho))
            else:
                continue
        except Exception:
            continue  # manifest ilegível não derruba a auditoria
        if nome_proj and projeto.nome == os.path.basename(raiz):
            projeto.nome = nome_proj
        if lic and not projeto.licenca:
            projeto.licenca = lic
        for dep in deps:
            registrar(dep)
    projeto.dependencias = list(por_chave.values())
    return projeto
