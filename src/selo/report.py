"""Relatório em texto do livro de registro."""
CARIMBO = {"aprovado": "APROVADO", "revisar": "REVISAR ",
           "impedido": "IMPEDIDO"}


def formatar(rel):
    p = rel["projeto"]
    linhas = [
        "ARA 461 — Selo · Cada licença, com seu selo",
        f"Projeto: {p['nome']} · licença declarada: "
        f"{p['licenca'] or '(nenhuma)'} ({p['categoria']})",
        f"Arquivo LICENSE: {'presente' if p['tem_license'] else 'AUSENTE'}"
        f" · NOTICE: {'presente' if p['tem_notice'] else 'ausente'}",
        f"Dependências: {rel['total']} · aprovadas "
        f"{rel['contagem']['aprovado']} · revisar "
        f"{rel['contagem']['revisar']} · impedidas "
        f"{rel['contagem']['impedido']}",
        f"Nota: {rel['nota']}/100 · risco agregado: {rel['risco']}",
        "",
        "Livro de registro:",
    ]
    for i, dep in enumerate(rel["dependencias"], 1):
        lic = dep["licenca"] or "(sem licença)"
        linhas.append(
            f"  fl. {i:02d} [{CARIMBO[dep['veredito']]}] {dep['nome']}"
            f"@{dep['versao'] or '?'} — {lic} "
            f"({', '.join(dep['categorias'])})")
        for motivo in dep["motivos"]:
            linhas.append(f"         · {motivo}")
    if rel["achados"]:
        linhas += ["", "Achados do cartório:"]
        for achado in rel["achados"]:
            linhas.append(f"  [{achado['gravidade']}] {achado['tipo']}: "
                          f"{achado['detalhe']}")
    linhas += ["", "Auditoria heurística e local; não é aconselhamento "
                   "jurídico."]
    return "\n".join(linhas) + "\n"
