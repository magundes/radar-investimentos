import html
import unicodedata
import re
import os
import json
import urllib.request
from datetime import datetime
from pathlib import Path

try:
    from validacao_links import tem_paywall
except ImportError:
    def tem_paywall(url):
        return False


def _carregar_env():
    """Carrega segredos de Scripts/.env (fora do Git) para o ambiente."""
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        with open(caminho, "r", encoding="utf-8", errors="replace") as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith("#") or "=" not in linha:
                    continue
                chave, _, valor = linha.partition("=")
                chave = chave.strip()
                if chave and chave not in os.environ:
                    os.environ[chave] = valor.strip().strip('"').strip("'")
    except OSError:
        pass


_carregar_env()

# === CONFIGURAÇÕES ===
REPO_DIR = Path(r"C:\Users\mathe\Documents\radar-investimentos")
INDEX_PATH = REPO_DIR / "index.html"
TEMPLATE_PATH = REPO_DIR / "template_base.html"

# === NEWSLETTER (assinatura anual Pix R$ 12) ===
# PIX_CODE vem do ambiente (.env, fora do Git) — nunca hardcode.
PIX_CODE = os.getenv("PIX_CODE", "")
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSdlNc0UYvXq7WoKY3d4lU29XGWYWMCbQtP0-pRgxE243u4gEw/viewform"

# Ordem, titulos e limites dos 6 eixos editoriais
EIXOS_ORDEM = ["Bolsa Brasil & B3", "Macro", "Global", "Tech", "Cripto", "Teses"]
EIXOS_TITULO = [
    "Bolsa Brasil &amp; B3 (Ações / FIIs / Dividendos)",
    "Macro, Juros &amp; Câmbio (Brasil)",
    "Mercados Globais: Ocidente &amp; Oriente",
    "Tecnologia, IA &amp; Semicondutores",
    "Criptoativos &amp; Web3 (BTC / ETH / ETFs / Regulação)",
    "Teses &amp; Divergências de Mercado (Bull vs. Bear)",
]
EIXOS_TAB = [
    "Bolsa Brasil &amp; B3",
    "Macro, Juros &amp; Câmbio",
    "Mercados Globais: Ocidente &amp; Oriente",
    "Tecnologia, IA &amp; Semicondutores",
    "Criptoativos &amp; Web3",
    "Teses &amp; Divergências de Mercado",
]
LIMITE_POR_EIXO = [11, 11, 11, 11, 11, 11]

def get_crypto_data():
    try:
        url = "https://economia.awesomeapi.com.br/last/BTC-BRL,ETH-BRL,SOL-BRL"
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read().decode())
            return {
                "BTC": {"price": float(data["BTCBRL"]["bid"]), "pct": float(data["BTCBRL"]["pctChange"])},
                "ETH": {"price": float(data["ETHBRL"]["bid"]), "pct": float(data["ETHBRL"]["pctChange"])},
                "SOL": {"price": float(data["SOLBRL"]["bid"]), "pct": float(data["SOLBRL"]["pctChange"])}
            }
    except:
        return {
            "BTC": {"price": 500000.0, "pct": 1.5},
            "ETH": {"price": 15000.0, "pct": -0.8},
            "SOL": {"price": 1000.0, "pct": 2.1}
        }

def format_ptbr(value):
    s = f"{value:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def _norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _busca_item(it):
    return _norm(" ".join([it.get("titulo") or "", it.get("resumo") or "", it.get("fonte") or ""]))


def _escapar(s):
    return html.escape(s or "", quote=True)

def _fonte(titulo):
    partes = (titulo or "").rsplit(" - ", 1)
    if len(partes) == 2:
        fonte = partes[1].strip()
        if 1 < len(fonte) <= 45:
            return fonte
    return "Radar"

def _sem_fonte(titulo):
    t = titulo or ""
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def _chave(titulo):
    return re.sub(r"\s+", " ", _sem_fonte(titulo).strip().lower())

def _selecionar(eixos):
    por_nome = {}
    for e in eixos or []:
        nome = (e.get("nome") or "").strip()
        por_nome.setdefault(nome, []).extend(e.get("itens") or [])
    vistos = set()
    selecao = []
    for idx, nome in enumerate(EIXOS_ORDEM):
        itens = []
        for it in por_nome.get(nome, []):
            titulo = (it.get("titulo") or "").strip()
            link = (it.get("link") or "").strip()
            if len(titulo) < 15 or not link.startswith("http"):
                continue
            chave = _chave(titulo)
            if len(chave) < 10 or chave in vistos:
                continue
            vistos.add(chave)
            selecao_item = {"titulo": titulo, "link": link, "fonte": _fonte(titulo)}
            if it.get("score"):
                selecao_item["score"] = it["score"]
            if it.get("tag"):
                selecao_item["tag"] = it["tag"]
            if tem_paywall(link):
                selecao_item["paywall"] = True
            hora = (it.get("hora") or "").strip()
            if hora:
                selecao_item["hora"] = hora
            resumo = (it.get("resumo") or "").strip()
            if resumo and chave not in _chave(resumo) and _chave(resumo) not in chave:
                selecao_item["resumo"] = resumo
            itens.append(selecao_item)
            if len(itens) >= LIMITE_POR_EIXO[idx]:
                break
        # Ranking por score estrutural (foco mercado): PL 743 / concessão /
        # regulação sobem para o topo do eixo.
        itens.sort(key=lambda x: x.get("score", 0), reverse=True)
        selecao.append(itens)
    return selecao

def _hora_html(it):
    hora = it.get("hora")
    if not hora:
        return ""
    return f' <span class="hora" style="color:var(--muted); font-size:0.72rem; margin-left:6px;">{_escapar(hora)}</span>'

def _selo_paywall(it):
    return ' <span class="selo-assinante">Assinante</span>' if it.get("paywall") else ""

def _resumo_ou_texto(it):
    if it.get("resumo"):
        return it["resumo"]
    return f'{_sem_fonte(it["titulo"])} {it["fonte"]}'.strip()

def _card_html(it):
    p = f'\n              <p>{_escapar(_resumo_ou_texto(it))}</p>'
    return (
        f'            <article class="card searchable" data-busca="{_escapar(_busca_item(it))}">\n'
        '              <div>\n'
        f'                <div class="meta"><span class="badge">{_escapar(it["fonte"])}</span>{_hora_html(it)}{_selo_paywall(it)}</div>\n'
        f'                <h3><a href="{_escapar(it["link"])}" target="_blank" rel="noopener">{_escapar(it["titulo"])}</a></h3>\n'
        '              </div>'
        f'{p}\n'
        '            </article>'
    )

def _lead_html(it):
    p = f'\n              <p>{_escapar(_resumo_ou_texto(it))}</p>'
    return (
        f'            <article class="lead-side-card searchable" data-busca="{_escapar(_busca_item(it))}">\n'
        f'              <div class="meta"><span class="badge">{_escapar(it["fonte"])}</span>{_hora_html(it)}{_selo_paywall(it)}</div>\n'
        f'              <h3><a href="{_escapar(it["link"])}" target="_blank" rel="noopener">{_escapar(it["titulo"])}</a></h3>{p}\n'
        '            </article>'
    )

def _montar_noticias(selecao, data_br):
    total = sum(len(s) for s in selecao)
    if total == 0 or any(len(s) == 0 for s in selecao):
        raise RuntimeError("Coleta insuficiente para montar a edicao (eixo vazio).")
    hero_item = selecao[0][0]
    lados = [selecao[1][0], selecao[3][0], selecao[4][0]]
    parte = []
    parte.append('    <section class="hero-front" data-eixo="hero">')
    parte.append(f'          <article class="hero-main searchable" data-busca="{_escapar(_busca_item(hero_item))}">')
    parte.append(f'            <div class="kicker">MANCHETE DO DIA • {EIXOS_TAB[0]}</div>')
    parte.append(f'            <h2 class="hero-title"><a href="{_escapar(hero_item["link"])}" target="_blank" rel="noopener">{_escapar(hero_item["titulo"])}</a></h2>')
    parte.append(f'            <p class="hero-summary">{_escapar(_sem_fonte(hero_item["titulo"]))}</p>')
    parte.append(f'            <div class="meta-footer">{_escapar(hero_item["fonte"])}{_selo_paywall(hero_item)}</div>')
    parte.append('          </article>')
    parte.append('          <aside class="hero-side">')
    for it in lados:
        parte.append(_lead_html(it))
    parte.append('          </aside>')
    parte.append('        </section>')
    for i, itens in enumerate(selecao):
        parte.append(f'        <section class="eixo" data-eixo="eixo-{i}">')
        parte.append(f'          <h2 class="eixo-titulo">{EIXOS_TITULO[i]}</h2>')
        parte.append('          <div class="grid">')
        for it in itens:
            parte.append(_card_html(it))
        parte.append('          </div>')
        parte.append('        </section>')
    return "\n".join(parte), total

def _atualizar_noticias(template, eixos):
    selecao = _selecionar(eixos)
    data_br = datetime.now().strftime("%d/%m/%Y")
    corpo, total = _montar_noticias(selecao, data_br)

    template = re.sub(r'<title>Radar de Investimentos — .*?</title>',
                      f'<title>Radar de Investimentos — {data_br}</title>', template, count=1)
    template = re.sub(r'<div class="sub">Edição de .*?</div>',
                      f'<div class="sub">Edição de {data_br} &bull; {total} Notícias Curadas</div>', template, count=1)
    botoes = [f'<button class="tab active" data-target="todos" onclick="filtrar(\'todos\', this)">Primeira Página ({total})</button>']
    for i, itens in enumerate(selecao):
        botoes.append(f'<button class="tab" data-target="eixo-{i}" onclick="filtrar(\'eixo-{i}\', this)">{EIXOS_TAB[i]} ({len(itens)})</button>')
    template = re.sub(r'<div class="tabs">.*?</div>', '<div class="tabs">' + "".join(botoes) + '</div>',
                      template, count=1, flags=re.DOTALL)

    ini = template.find("<main>")
    fim = template.find('<section class="newsletter-box">')
    if ini < 0 or fim < 0 or fim < ini:
        raise RuntimeError("Estrutura do template sem <main> ou newsletter-box.")
    template = template[:ini + len("<main>")] + "\n" + corpo + "\n    " + template[fim:]
    return template

def _aplicar_newsletter(template: str) -> str:
    if FORM_URL:
        sep = "&" if "?" in FORM_URL else "?"
        embed = FORM_URL + sep + "embedded=true"
    else:
        embed = ""
    template = template.replace("__FORM_URL__", FORM_URL)
    template = template.replace("__FORM_EMBED_URL__", embed)
    return template


def atualizar_index(eixos: list):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    template = _aplicar_newsletter(template)

    acoes = [
        ("IBOV", 125430.0, -0.66),
        ("PETR4", 38.91, -0.33),
        ("VALE3", 54.59, -1.11),
        ("ITUB4", 37.97, 0.96)
    ]
    
    ticker_items = ""
    for name, price, pct in acoes:
        is_pos = pct >= 0
        arrow = "▲" if is_pos else "▼"
        color = "#00c853" if is_pos else "#ff1744"
        sign = "+" if is_pos else "-"
        price_str = format_ptbr(price)
        pct_str = f"{sign}{abs(pct):.2f}% {arrow}"
        ticker_items += (
            f'<span class="rt-item"><strong class="rt-sym">{name}</strong> '
            f'<span data-ticker="{name}" class="rt-price">{price_str}</span> '
            f'<span data-ticker-pct="{name}" class="rt-pct" style="color:{color}">{pct_str}</span></span>'
        )

    cryptos = get_crypto_data()
    for name, q in cryptos.items():
        pct = q["pct"]
        is_pos = pct >= 0
        arrow = "▲" if is_pos else "▼"
        color = "#00c853" if is_pos else "#ff1744"
        sign = "+" if is_pos else "-"
        price_str = format_ptbr(q["price"])
        pct_str = f"{sign}{abs(pct):.2f}% {arrow}"
        ticker_items += (
            f'<span class="rt-item"><strong class="rt-sym">{name}</strong> '
            f'<span data-ticker="{name}" class="rt-price">{price_str}</span> '
            f'<span data-ticker-pct="{name}" class="rt-pct" style="color:{color}">{pct_str}</span></span>'
        )

    ticker_content = (
        f'<div class="rt-track">'
        f'<div class="rt-group">{ticker_items}</div>'
        f'<div class="rt-group">{ticker_items}</div>'
        f'</div>'
    )
    
    template = re.sub(
        r'(<!-- TICKER_START -->)(.*?)(<!-- TICKER_END -->)',
        r'\1' + ticker_content + r'\3',
        template,
        flags=re.DOTALL
    )

    if eixos:
        template = _atualizar_noticias(template, eixos)

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(template)
    print("index.html gerado com sucesso!")


# === NEWSLETTER POR E-MAIL (HTML inline, sem CSS externo nem JS) ===
EMAIL_NOME = "Radar de Investimentos"
EMAIL_SUBTITULO = "Pregão Matinal • Ações, Global, Tech & Crypto"
EMAIL_SITE = "https://pregaomatinal.com.br/"


def _email_dek(texto, limite=180):
    t = re.sub(r"\s+", " ", (texto or "")).strip()
    if len(t) <= limite:
        return t
    jan = t[:limite]
    fins = list(re.finditer(r"[.!?](?=\s|$)", jan))
    if fins and fins[-1].end() >= limite * 0.5:
        return jan[:fins[-1].end()].rstrip() + "…"
    esp = jan.rfind(" ")
    if esp > 0:
        return jan[:esp].rstrip(" ,;:-–—") + "…"
    return jan.rstrip() + "…"


def manchetes_email(eixos, max_por_eixo=2, limite=13):
    """Seleciona as manchetes do dia a partir do mesmo `eixos` de atualizar_index()."""
    selecao = _selecionar(eixos)
    if not selecao or not selecao[0]:
        raise RuntimeError("Sem itens para o e-mail.")

    def _m(it, cartola):
        return {
            "cartola": cartola,
            "titulo": _sem_fonte(it["titulo"]),
            "linha_fina": it.get("resumo") or "",
            "link": it["link"],
            "fonte": it.get("fonte") or "",
        }

    hero = selecao[0][0]
    manchetes = [_m(hero, "Manchete do dia • " + html.unescape(EIXOS_TAB[0]))]
    vistos = {hero["link"]}
    for i, itens in enumerate(selecao):
        n = 0
        for it in itens:
            if len(manchetes) >= limite:
                break
            if it["link"] in vistos:
                continue
            if n >= max_por_eixo:
                break
            manchetes.append(_m(it, html.unescape(EIXOS_TAB[i])))
            vistos.add(it["link"])
            n += 1
        if len(manchetes) >= limite:
            break
    return manchetes


def _email_item_html(m, destaque=False):
    cartola = _escapar(html.unescape(m.get("cartola") or ""))
    titulo = _escapar(m.get("titulo") or "")
    dek = _email_dek(m.get("linha_fina") or "")
    link = _escapar(m.get("link") or "#")
    fonte = (m.get("fonte") or "").strip()
    rotulo = _escapar(("Ler no " + fonte) if fonte else "Ler matéria")
    if destaque:
        tamanho, fundo, cor_cartola = "25px", "background-color:#F8F5EE;", "#7A5C22"
    else:
        tamanho, fundo, cor_cartola = "19px", "", "#9A7B3C"
    dek_html = (
        f'<p style="margin:0 0 10px 0;font-family:Arial,Helvetica,sans-serif;font-size:14px;'
        f'line-height:1.55;color:#3B3F45;">{_escapar(dek)}</p>' if dek else ""
    )
    return (
        f'<tr><td style="padding:22px 30px 18px 30px;{fundo}border-bottom:1px solid #E8E1D2;">'
        f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:1.6px;'
        f'text-transform:uppercase;color:{cor_cartola};font-weight:bold;">{cartola}</div>'
        f'<h2 style="margin:7px 0 8px 0;font-family:Georgia,\'Times New Roman\',serif;font-size:{tamanho};'
        f'line-height:1.25;color:#14181D;font-weight:bold;">{titulo}</h2>'
        f'{dek_html}'
        f'<a href="{link}" target="_blank" rel="noopener" style="font-family:Arial,Helvetica,sans-serif;'
        f'font-size:12px;color:#7A5C22;text-decoration:underline;">{rotulo} →</a>'
        f'</td></tr>'
    )


def gerar_html_email(manchetes_ou_eixos, data_br):
    """Newsletter em HTML inline (sem CSS externo, sem JS) do Pregão Matinal.

    Aceita a lista pronta de manchetes (cartola, titulo, linha_fina, link, fonte)
    ou a lista `eixos` de atualizar_index(). A primeira manchete é o destaque.
    """
    if manchetes_ou_eixos and isinstance(manchetes_ou_eixos[0], dict) and "itens" in manchetes_ou_eixos[0]:
        manchetes = manchetes_email(manchetes_ou_eixos)
    else:
        manchetes = list(manchetes_ou_eixos)
    manchetes = manchetes[:13]
    linhas = "".join(_email_item_html(m, destaque=(i == 0)) for i, m in enumerate(manchetes))
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{EMAIL_NOME} — {_escapar(data_br)}</title>
</head>
<body style="margin:0;padding:0;background-color:#F8F5EE;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F8F5EE;">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background-color:#FFFDF8;border:1px solid #DED8C9;">
<tr><td style="padding:30px 30px 22px 30px;background-color:#F8F5EE;border-top:4px solid #9A7B3C;border-bottom:1px solid #DED8C9;font-family:Arial,Helvetica,sans-serif;">
<div style="font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#9A7B3C;font-weight:bold;">{_escapar(EMAIL_SUBTITULO)}</div>
<h1 style="margin:8px 0 6px 0;font-family:Georgia,'Times New Roman',serif;font-size:30px;line-height:1.1;color:#14181D;">{_escapar(EMAIL_NOME)}</h1>
<div style="font-size:13px;color:#7A5C22;font-weight:bold;">Edição de {_escapar(data_br)}</div>
</td></tr>
{linhas}
<tr><td style="padding:22px 30px 26px 30px;background-color:#F8F5EE;border-top:1px solid #DED8C9;font-family:Arial,Helvetica,sans-serif;">
<p style="margin:0 0 6px 0;font-size:13px;line-height:1.5;color:#5B5648;">Leia a edição completa, com todas as seções, em <a href="{EMAIL_SITE}" target="_blank" rel="noopener" style="color:#7A5C22;font-weight:bold;text-decoration:underline;">pregaomatinal.com.br</a>.</p>
<p style="margin:0;font-size:11px;color:#8A8372;">Você recebe este e-mail porque assinou a newsletter do Pregão Matinal.</p>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""
