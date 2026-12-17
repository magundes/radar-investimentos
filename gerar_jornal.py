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

def format_ptbr(value):
    s = f"{value:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def atualizar_index(eixos: list):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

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

    noticias_html = "".join([
        f'<article class="card"><h3><a href="{it["link"]}" target="_blank">{html.escape(it["titulo"])}</a></h3></article>'
        for eixo in eixos for it in eixo.get("itens", []) if len(it.get("titulo", "")) >= 10
    ])
    template = re.sub(
        r'(<!-- NOTICIAS_START -->)(.*?)(<!-- NOTICIAS_END -->)',
        r'\1' + f'<div class="grid">{noticias_html}</div>' + r'\3',
        template,
        flags=re.DOTALL
    )
    
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(template)
    print("index.html gerado com sucesso!")
