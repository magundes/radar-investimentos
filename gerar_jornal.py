import html
import re
import subprocess
import os
import json
import urllib.request
from pathlib import Path

# === CONFIGURAÇÕES ===
REPO_DIR = Path(r"C:\Users\mathe\Documents\radar-investimentos")
INDEX_PATH = REPO_DIR / "index.html"
TEMPLATE_PATH = REPO_DIR / "template_base.html"

def get_market_data():
    try:
        url = "https://economia.awesomeapi.com.br/last/USD-BRL,BTC-USD,ETH-USD"
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read().decode())
            res = {}
            if "USDBRL" in data: res["DÓLAR"] = {"price": float(data["USDBRL"]["bid"]), "pct": float(data["USDBRL"]["pctChange"])}
            if "BTCUSD" in data: res["BTC"] = {"price": float(data["BTCUSD"]["bid"]), "pct": float(data["BTCUSD"]["pctChange"])}
            if "ETHUSD" in data: res["ETH"] = {"price": float(data["ETHUSD"]["bid"]), "pct": float(data["ETHUSD"]["pctChange"])}
            return res
    except: return {}

def atualizar_index(eixos: list):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    # 1. Ticker (Gerar HTML com data-ticker)
    quotes = get_market_data()
    ticker_html = ""
    for name, q in quotes.items():
        color = "#00c853" if q['pct'] >= 0 else "#ff1744"
        ticker_html += f'<span class="rt-item"><strong class="rt-sym">{name}</strong> <span data-ticker="{name}" class="rt-price">{q["price"]:.2f}</span> <span class="rt-pct" style="color:{color};">{q["pct"]:+1.2f}%</span></span><span class="rt-sep">|</span>'
    
    # 2. Injetar Script JS no template antes do </body>
    js_script = """<script>
    async function atualizarTicker() {
        try {
            const res = await fetch("https://economia.awesomeapi.com.br/last/USD-BRL,BTC-USD,ETH-USD");
            const data = await res.json();
            const map = {"DÓLAR": "USDBRL", "BTC": "BTCUSD", "ETH": "ETHUSD"};
            document.querySelectorAll('[data-ticker]').forEach(el => {
                const name = el.getAttribute('data-ticker');
                if (map[name] && data[map[name]]) {
                    const val = data[map[name]];
                    const pct = parseFloat(val.pctChange);
                    el.innerText = parseFloat(val.bid).toFixed(2);
                    const pctEl = el.nextElementSibling;
                    pctEl.innerText = pct.toFixed(2) + "%";
                    pctEl.style.color = pct >= 0 ? "#00c853" : "#ff1744";
                }
            });
        } catch(e) {}
    }
    setInterval(atualizarTicker, 60000);
    </script>"""
    if "atualizarTicker" not in template:
        template = template.replace("</body>", js_script + "</body>")

    # 3. Notícias
    noticias_html = ""
    for eixo in eixos:
        cards = "".join([f'<article class="card"><h3><a href="{it["link"]}" target="_blank">{html.escape(it["titulo"])}</a></h3></article>' for it in eixo.get("itens", []) if len(it.get("titulo", "")) >= 10])
        if cards: noticias_html += f'<h2 class="eixo-titulo">{html.escape(eixo["nome"])}</h2><div class="grid">{cards}</div>'
    
    # Substituição idempotente
    def replace_section(html_str, start, end, content):
        return re.sub(f'{start}.*?{end}', f'{start}{content}{end}', html_str, flags=re.DOTALL)

    template = replace_section(template, "<!-- TICKER_START -->", "<!-- TICKER_END -->", f'<div class="rt-track">{ticker_html}</div>')
    template = replace_section(template, "<!-- NOTICIAS_START -->", "<!-- NOTICIAS_END -->", f'<div class="grid">{noticias_html}</div>')
    
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(template)
