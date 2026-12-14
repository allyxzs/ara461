"""Página única: livro de registro de cartório antigo (100% offline)."""
import html

CARIMBO = {"aprovado": "APROVADO", "revisar": "REVISAR",
           "impedido": "IMPEDIDO"}


def _linha(i, dep):
    lic = html.escape(dep["licenca"] or "(sem licença)")
    motivos = "".join(f"<li>{html.escape(m)}</li>" for m in dep["motivos"])
    return f"""
    <article class="folha" data-veredito="{dep['veredito']}">
      <span class="numero">fl. {i:02d}</span>
      <div class="assento">
        <h3>{html.escape(dep['nome'])}<small>@{html.escape(dep['versao'] or '?')}
        · {html.escape(dep['ecossistema'] or 'local')}</small></h3>
        <p class="licenca">{lic} <em>({html.escape(', '.join(dep['categorias']))})</em></p>
        <ul>{motivos}</ul>
      </div>
      <span class="carimbo {dep['veredito']}">{CARIMBO[dep['veredito']]}</span>
      <span class="rubrica" aria-hidden="true">§</span>
    </article>"""


def pagina(rel):
    p = rel["projeto"]
    folhas = "\n".join(_linha(i, d)
                       for i, d in enumerate(rel["dependencias"], 1))
    achados = "".join(
        f"<li><b>{html.escape(a['tipo'])}</b> — {html.escape(a['detalhe'])}</li>"
        for a in rel["achados"])
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 461 — Selo · Livro de Registro de Licenças</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#4a3620;background-image:repeating-linear-gradient(
  93deg,#4a3620 0 46px,#513c24 46px 92px);color:#243447;
  font-family:Georgia,'Times New Roman',serif;padding:26px 14px 44px}}
.livro{{max-width:920px;margin:auto;background:#fbf5df;position:relative;
  border:3px double #8a6d3b;box-shadow:14px 18px 0 rgba(0,0,0,.35);
  padding:34px 44px 40px 84px;
  background-image:repeating-linear-gradient(#fbf5df 0 29px,#c3d0de 29px 30px)}}
.livro::before{{content:"";position:absolute;top:0;bottom:0;left:62px;
  width:2px;background:rgba(192,57,43,.55)}}
.fita{{position:absolute;top:-8px;right:64px;width:26px;height:190px;
  background:#7d1f2d;clip-path:polygon(0 0,100% 0,100% 100%,50% 88%,0 100%);
  box-shadow:2px 2px 4px rgba(0,0,0,.3)}}
h1{{font-family:'Segoe Script','Brush Script MT',cursive;font-weight:400;
  font-size:44px;margin:0;color:#1d3557}}
.slogan{{font-style:italic;color:#5a4a2a;margin:2px 0 4px;font-size:18px}}
.termo{{border-top:1px solid #8a6d3b;border-bottom:1px solid #8a6d3b;
  padding:8px 0;margin:16px 0;font-size:16px;line-height:1.55}}
.termo b{{color:#1d3557}}
.carimbos{{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0 8px}}
button.carimbo-btn{{cursor:pointer;background:transparent;
  font-family:Georgia,serif;font-weight:700;letter-spacing:2px;
  padding:8px 16px;border:3px double currentColor;border-radius:4px;
  transform:rotate(-3deg);font-size:16px}}
button.carimbo-btn:nth-child(2){{transform:rotate(2deg)}}
button.carimbo-btn:nth-child(3){{transform:rotate(-1.5deg)}}
button.carimbo-btn:nth-child(4){{transform:rotate(3deg);color:#5a4a2a}}
button.carimbo-btn[aria-pressed="true"]{{background:rgba(255,255,255,.65);
  outline:2px dashed currentColor;outline-offset:3px}}
.aprovado{{color:#2e6b34}}.revisar{{color:#9a6a08}}.impedido{{color:#a11f1f}}
.folha{{position:relative;display:flex;gap:14px;align-items:flex-start;
  padding:13px 0 10px;border-bottom:1px dotted #8a6d3b}}
.folha[hidden]{{display:none}}
.numero{{font-style:italic;color:#7a5c22;min-width:52px;padding-top:4px}}
.assento{{flex:1}}
.assento h3{{margin:0;font-size:20px;color:#1d3557}}
.assento h3 small{{font-size:13px;color:#5a4a2a;font-weight:400}}
.licenca{{margin:2px 0;font-family:'Courier New',monospace;font-size:15px}}
.assento ul{{margin:2px 0 0;padding-left:18px;color:#3c4a5a;font-size:14.5px}}
span.carimbo{{font-weight:700;letter-spacing:2px;border:3px double currentColor;
  padding:5px 12px;border-radius:4px;transform:rotate(-6deg);opacity:.88;
  margin-top:8px;white-space:nowrap}}
span.carimbo.revisar{{transform:rotate(4deg)}}
span.carimbo.impedido{{transform:rotate(-9deg)}}
.rubrica{{position:absolute;left:-58px;top:16px;color:#1d4e89;
  font-family:'Segoe Script',cursive;font-size:20px;transform:rotate(-8deg)}}
.selo{{position:absolute;right:34px;bottom:26px;width:104px;height:104px;
  transition:transform .8s ease}}
.selo:hover{{transform:rotate(38deg) scale(1.06)}}
.achados{{margin-top:22px}}
.achados h2{{font-family:'Segoe Script',cursive;font-weight:400;
  font-size:28px;color:#1d3557;margin:0 0 6px}}
.rodape{{margin-top:26px;font-size:13.5px;color:#5a4a2a;font-style:italic;
  max-width:640px}}
@media(max-width:640px){{.livro{{padding:24px 18px 130px 44px}}
  .livro::before{{left:32px}}.rubrica{{left:-30px}}h1{{font-size:34px}}}}
</style></head><body>
<main class="livro">
  <div class="fita" aria-hidden="true"></div>
  <h1>Livro de Registro de Licenças</h1>
  <p class="slogan">ARA 461 — Selo · Cada licença, com seu selo.</p>
  <p class="termo">Lavrado nesta data o exame do projeto
    <b>{html.escape(p['nome'])}</b>, cuja licença declarada é
    <b>{html.escape(p['licenca'] or '(nenhuma)')}</b>
    ({html.escape(p['categoria'])}). Arquivo LICENSE
    <b>{'presente' if p['tem_license'] else 'AUSENTE'}</b>; NOTICE
    <b>{'presente' if p['tem_notice'] else 'ausente'}</b>.
    Foram assentadas <b>{rel['total']} dependências</b>:
    {rel['contagem']['aprovado']} aprovadas,
    {rel['contagem']['revisar']} a revisar e
    {rel['contagem']['impedido']} impedidas.
    Nota do livro: <b>{rel['nota']}/100</b> · risco agregado
    <b>{html.escape(rel['risco'])}</b>.</p>
  <nav class="carimbos" aria-label="Filtrar pelo carimbo">
    <button class="carimbo-btn aprovado" data-filtro="aprovado"
      aria-pressed="false">APROVADO · {rel['contagem']['aprovado']}</button>
    <button class="carimbo-btn revisar" data-filtro="revisar"
      aria-pressed="false">REVISAR · {rel['contagem']['revisar']}</button>
    <button class="carimbo-btn impedido" data-filtro="impedido"
      aria-pressed="false">IMPEDIDO · {rel['contagem']['impedido']}</button>
    <button class="carimbo-btn" data-filtro="todas"
      aria-pressed="true">LIVRO INTEIRO</button>
  </nav>
  <section id="folhas">{folhas}</section>
  <section class="achados"><h2>Observações do tabelião</h2>
    <ul>{achados or '<li>Nenhuma observação.</li>'}</ul></section>
  <svg class="selo" viewBox="0 0 120 120" role="img"
       aria-label="Selo de cera vermelha do ARA 461">
    <circle cx="60" cy="60" r="46" fill="#9e1b1b"/>
    <circle cx="28" cy="82" r="20" fill="#9e1b1b"/>
    <circle cx="92" cy="80" r="22" fill="#9e1b1b"/>
    <circle cx="34" cy="34" r="18" fill="#9e1b1b"/>
    <circle cx="88" cy="36" r="19" fill="#9e1b1b"/>
    <circle cx="60" cy="60" r="34" fill="none" stroke="#d98a8a"
      stroke-width="2" stroke-dasharray="4 3"/>
    <text x="60" y="68" text-anchor="middle" font-family="Georgia,serif"
      font-size="20" fill="#f6d9d9">461</text>
  </svg>
  <p class="rodape">Exame feito na própria máquina, só com leitura de
  texto local — sem rede e sem executar código auditado. Auditoria
  heurística; não é aconselhamento jurídico. Clique num carimbo para
  filtrar o livro; passe o mouse no selo de cera.</p>
</main>
<script>
const botoes=document.querySelectorAll("[data-filtro]");
botoes.forEach(b=>b.addEventListener("click",()=>{{
  botoes.forEach(x=>x.setAttribute("aria-pressed","false"));
  b.setAttribute("aria-pressed","true");
  const f=b.dataset.filtro;
  document.querySelectorAll(".folha").forEach(folha=>{{
    folha.hidden = f!=="todas" && folha.dataset.veredito!==f;
  }});
}}));
</script>
</body></html>
"""
