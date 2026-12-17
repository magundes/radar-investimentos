import html
import re
import os
import json
import urllib.request
from pathlib import Path

# === CONFIGURAÇÕES ===
REPO_DIR = Path(r"C:\Users\mathe\Documents\radar-investimentos")
INDEX_PATH = REPO_DIR / "index.html"
TEMPLATE_PATH = REPO_DIR / "template_base.html"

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
    except: return {}

def atualizar_index(eixos: list):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    # Destaques Ações (Estático)
    acoes = [("IBOV", "125.430", "-0,66% ▼"), ("PETR4", "38,91", "-0,33% ▼"), ("VALE3", "54,59", "-1,11% ▼"), ("ITUB4", "37,97", "+0,96% ▲")]
    acoes_html = "".join([f'<span class="rt-item"><strong class="rt-sym">{a[0]}</strong> <span class="rt-price">{a[1]}</span> <span class="rt-pct" style="color:{"#00c853" if "+" in a[2] else "#ff1744"}">{a[2]}</span></span><span class="rt-sep">|</span>' for a in acoes])

    # Destaques Crypto (Dinâmico)
    cryptos = get_crypto_data()
    crypto_html = "".join([f'<span class="rt-item"><strong class="rt-sym">{name}</strong> <span data-ticker="{name}" class="rt-price">{q["price"]:.2f}</span> <span class="rt-pct" style="color:{"#00c853" if q["pct"]>=0 else "#ff1744"}">{q["pct"]:+1.2f}%</span></span><span class="rt-sep">|</span>' for name, q in cryptos.items()])

    ticker_final = f'{acoes_html}<span class="rt-sep" style="border-left:2px solid #555; margin:0 10px;"></span>{crypto_html}'
    template = re.sub(r'(<!-- TICKER_START -->)(.*?)(<!-- TICKER_END -->)', r'\1' + f'<div class="rt-track">{ticker_final}</div>' + r'\3', template, flags=re.DOTALL)

    # Injeção Notícias
    noticias_html = "".join([f'<article class="card"><h3><a href="{it["link"]}" target="_blank">{html.escape(it["titulo"])}</a></h3></article>' for eixo in eixos for it in eixo.get("itens", []) if len(it.get("titulo", "")) >= 10])
    template = re.sub(r'(<!-- NOTICIAS_START -->)(.*?)(<!-- NOTICIAS_END -->)', r'\1' + f'<div class="grid">{noticias_html}</div>' + r'\3', template, flags=re.DOTALL)
    
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(template)
