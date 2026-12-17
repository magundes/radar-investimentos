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
    except:
        return {
            "BTC": {"price": 500000.0, "pct": 1.5},
            "ETH": {"price": 15000.0, "pct": -0.8},
            "SOL": {"price": 1000.0, "pct": 2.1}
        }

def atualizar_index(eixos: list):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    acoes = [
        ("IBOV", "125.430", "-0,66% ▼", "#ff1744"),
        ("PETR4", "38,91", "-0,33% ▼", "#ff1744"),
        ("VALE3", "54,59", "-1,11% ▼", "#ff1744"),
        ("ITUB4", "37,97", "+0,96% ▲", "#00c853")
    ]
    acoes_html = "".join([
        f'<span class="rt-item"><strong class="rt-sym">{a[0]}</strong> <span class="rt-price">{a[1]}</span> <span class="rt-pct" style="color:{a[3]}">{a[2]}</span></span>'
        for a in acoes
    ])

    cryptos = get_crypto_data()
    crypto_html = ""
    for name, q in cryptos.items():
        pct = q["pct"]
        is_pos = pct >= 0
        arrow = "▲" if is_pos else "▼"
        color = "#00c853" if is_pos else "#ff1744"
        price_str = f"{q['price']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        sign = "+" if is_pos else "-"
        pct_full = f"{sign}{abs(pct):.2f}% {arrow}"
        crypto_html += f'<span class="rt-item"><strong class="rt-sym">{name}</strong> <span data-ticker="{name}" class="rt-price">{price_str}</span> <span data-ticker-pct="{name}" class="rt-pct" style="color:{color}">{pct_full}</span></span>'

    single_track = acoes_html + crypto_html
    ticker_content = f'<div class="rt-track"><div class="rt-group">{single_track}</div><div class="rt-group">{single_track}</div></div>'
    
    template = re.sub(r'(<!-- TICKER_START -->)(.*?)(<!-- TICKER_END -->)', r'\1' + ticker_content + r'\3', template, flags=re.DOTALL)

    # Injeção Notícias
    noticias_html = "".join([f'<article class="card"><h3><a href="{it["link"]}" target="_blank">{html.escape(it["titulo"])}</a></h3></article>' for eixo in eixos for it in eixo.get("itens", []) if len(it.get("titulo", "")) >= 10])
    template = re.sub(r'(<!-- NOTICIAS_START -->)(.*?)(<!-- NOTICIAS_END -->)', r'\1' + f'<div class="grid">{noticias_html}</div>' + r'\3', template, flags=re.DOTALL)
    
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(template)
    print("index.html gerado com sucesso!")
