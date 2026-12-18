import sys
import os
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
import gerar_jornal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validacao_links
import funil_estrutural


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

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

FEEDS = {
    "Bolsa Brasil & B3": [
        ("InfoMoney", "https://news.google.com/rss/search?q=Ibovespa+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt"),
        ("Brazil Journal", "https://news.google.com/rss/search?q=B3+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt")
    ],
    "Macro": [("Selic", "https://news.google.com/rss/search?q=Selic+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt")],
    "Global": [
        ("FT", "https://www.ft.com/rss/home", "en"),
        ("Google News Global", "https://news.google.com/rss/search?q=global+markets+when:1d&hl=en-US&gl=US&ceid=US:en", "en")
    ],
    "Tech": [("Nvidia", "https://news.google.com/rss/search?q=Nvidia+when:1d&hl=en-US&gl=US&ceid=US:en", "en")],
    "Cripto": [
        ("CoinDesk", "https://news.google.com/rss/search?q=Bitcoin+when:1d&hl=en-US&gl=US&ceid=US:en", "en"),
        ("Cointelegraph", "https://cointelegraph.com/rss", "en"),
        ("Cripto BR", "https://news.google.com/rss/search?q=criptomoedas+when:1d&hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt")
    ],
    "Teses": [("Goldman", "https://news.google.com/rss/search?q=Goldman+Sachs+when:1d&hl=en-US&gl=US&ceid=US:en", "en")]
}

_ultimo_google = [0.0]

def _baixar(url):
    if "news.google.com" in url:
        espera = 8 - (time.time() - _ultimo_google[0])
        if espera > 0:
            time.sleep(espera)
        _ultimo_google[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read()

def coletar(enviar_email=True):
    dados_eixos = []
    descartados_fora_do_ar = 0
    for nome_eixo, fontes in FEEDS.items():
        itens = []
        for nome_fonte, url, _ in fontes:
            ok = False
            for tentativa in range(3):
                try:
                    root = ET.fromstring(_baixar(url))
                    import re as _re
                    from email.utils import parsedate_to_datetime
                    for item in root.findall(".//item"):
                        titulo = (item.findtext("title") or "").strip()
                        link = (item.findtext("link") or "").strip()
                        desc = item.findtext("description") or ""
                        desc = _re.sub(r"<[^>]+>", " ", desc)
                        desc = _re.sub(r"\s+", " ", desc).replace("&nbsp;", " ").strip()
                        if titulo and link:
                            if not validacao_links.link_esta_no_ar(link):
                                descartados_fora_do_ar += 1
                                continue
                            # Funil estrutural (foco "mercado"): prioriza impacto
                            # econômico/concessão/regulação; corta ruído; PL 743
                            # (eVTOL) recebe bônus como tese de investimento.
                            r = funil_estrutural.pontuar(titulo, desc, nome_fonte, foco="mercado")
                            if not r["aprovado"]:
                                continue
                            item_d = {"titulo": titulo, "link": link}
                            item_d["score"] = r["score"]
                            item_d["tag"] = r["tag"]
                            if desc:
                                item_d["resumo"] = desc[:280]
                            try:
                                pub = parsedate_to_datetime(item.findtext("pubDate") or "")
                                if pub is not None:
                                    item_d["hora"] = pub.astimezone().strftime("%H:%M")
                            except Exception:
                                pass
                            itens.append(item_d)
                    ok = True
                    break
                except Exception as e:
                    if tentativa < 2:
                        time.sleep(20)
                    else:
                        print(f"[aviso] feed {nome_fonte} falhou: {e}")
            if ok:
                print(f"  {nome_eixo} / {nome_fonte}: ok")
        print(f"{nome_eixo}: {len(itens)} itens")
        dados_eixos.append({"nome": nome_eixo, "itens": itens})

    gerar_jornal.atualizar_index(dados_eixos)

    # Validação rigorosa conforme regra 'execucao-verificada'
    repo_index = os.path.join(str(gerar_jornal.REPO_DIR), "index.html")
    tamanho_kb = os.path.getsize(repo_index) / 1024
    with open(repo_index, "r", encoding="utf-8") as f:
        html = f.read()

    print(f"Tamanho do index.html: {tamanho_kb:.2f} KB")
    print(f"Contagem de <article: {html.count('<article')}")
    print(f"Placeholder 'Exemplo': {'Exemplo' in html}")
    print(f"Descartados fora do ar: {descartados_fora_do_ar}")
    print(f"Selo Assinante: {html.count('selo-assinante')}")
    if enviar_email:
        _enviar_email_newsletter(dados_eixos)


def _enviar_email_newsletter(dados_eixos):
    try:
        _scripts = r"C:\Users\mathe\Scripts"
        if _scripts not in sys.path:
            sys.path.insert(0, _scripts)
        import enviar_newsletter
        r = enviar_newsletter.enviar_edicao(
            "pregao", dados=dados_eixos, data_br=datetime.now().strftime("%d/%m/%Y")
        )
        if r:
            print(f"[email] newsletter enviada: {r}", file=sys.stderr)
    except Exception as e:
        print(f"[email] falha ao enviar newsletter: {e}", file=sys.stderr)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-email", dest="enviar_email", action="store_false", help="Não enviar a newsletter por e-mail")
    parser.set_defaults(enviar_email=True)
    args = parser.parse_args()
    coletar(enviar_email=args.enviar_email)
