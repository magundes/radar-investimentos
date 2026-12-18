# STATUS.md — Radar Investimentos (Pregão Matinal)

Monitor diário de investimentos/macro/mercados (Bolsa B3, Macro, Global, Tech,
Cripto, Teses) parte do ecossistema Pregão Matinal. Coleta real via RSS (Google
News + FT + Cointelegraph etc.) → funil estrutural (`funil_estrutural.py`) →
`validacao_links.py` → `gerar_jornal.py` → `index.html` (GitHub Pages).

## Repo / Deploy

- Remote: `https://github.com/magundes/radar-investimentos.git`.
- Domínio: `pregaomatinal.com.br` (CNAME).
- Fonte de verdade: `C:\Users\mathe\Scripts\coletar_investimentos.py` +
  `gerar_jornal.py`. Este repo guarda a cópia publicada.

## Funil

Sequência rígida: Importância → Relevância → Utilidade Pública. Foco `mercado`
aceita fato econômico concreto (Selic, dólar, índice, cripto, commodity) além de
infra/regulação. Regra de ouro PL 743/2025 (eVTOL) sobe com tag INOVAÇÃO.

## Segurança

- `PIX_CODE` vem de `.env` (fora do Git) via `os.getenv`. `.env` no `.gitignore`.
- `validacao_links.py` e `funil_estrutural.py` com hash idêntico ao de `Scripts/`.
- Coleta com `--no-email` nos testes.

## Regras que não podem quebrar

1. Zero mock/placeholder/"Exemplo" no `index.html`.
2. `py_compile` sem erro.
3. 6 eixos editoriais; selo Assinante com contraste AA.
4. Links aprovados validados com HTTP < 400.
