"""Junta o modelo visual, a fonte e a grade de resultados em um único arquivo: ../simulador.html (abre sem internet)."""
import base64
import csv
import json
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
R = json.loads((AQUI / "resultados" / "resultados.json").read_text(encoding="utf-8"))
PESOS, ANOS = (0, 25, 50, 75, 100), ("30", "40", "50")
cen = [(w, liq, flx) for w in PESOS for liq in (0, 1) for flx in (0, 1)]          # índice c da página

suc = [[[R["principal"][f"{w}|{l}|{f}"]["sucessos"][h] for h in ANOS] for w, l, f in cen]]
for d in (2, 4):
    suc.append([[R["sensibilidade"][f"rf-{d}pp|{l}|{f}"][str(w)][h]["sucessos"] for h in ANOS] for w, l, f in cen])
gas = [[[R["principal"][f"{w}|{l}|1"]["gasto"][h][k] for k in ("menor_mediana", "menor_p5")] for h in ANOS]
       for w in PESOS for l in (0, 1)]
# percentis do patrimônio: [cenário][taxa][ano][p5, p50, p95], guardados como log1p em 16 bits
pct = np.array([R["principal"][f"{w}|{l}|{f}"]["pct"] for w, l, f in cen]).transpose(0, 3, 1, 2)
assert pct.shape == (20, 61, 50, 3), pct.shape
cod = np.round(np.log1p(pct) * 4000)
assert cod.max() < 65535
# a mesma grade em planilha, para conferência
JUROS = ("media 1994-2026", "2 p.p. menor", "4 p.p. menor")
with open(AQUI / "resultados" / "grade.csv", "w", newline="", encoding="utf-8") as f:
    e = csv.writer(f)
    e.writerow(["juros", "pct_acoes", "impostos_e_custos", "flexivel", "anos", "taxa_inicial", "sucessos_em_10000"])
    for j, nome in enumerate(JUROS):
        for c, (w, l, fl) in enumerate(cen):
            for h, anos in enumerate(ANOS):
                for t, n in zip(R["taxas"], suc[j][c][h]):
                    e.writerow([nome, w, l, fl, anos, t, n])

# base mensal, para a conta do modo "Juntar dinheiro", que roda no navegador
with open(AQUI / "resultados" / "base_mensal.csv", encoding="utf-8") as f:
    linhas = list(csv.DictReader(f))
base = {k: [float(x[c]) for x in linhas] for k, c in (("ipca", "ipca"), ("selic", "selic_nominal"), ("ibov", "ibov_nominal"))}

dados = {"suc": suc, "gas": gas, "base": base, "pct": base64.b64encode(cod.astype("<u2").tobytes()).decode()}

pagina = (AQUI / "visual" / "simulador_modelo.html").read_text(encoding="utf-8")
fontes = "\n".join(
    f"@font-face{{font-family:{nome};font-weight:100 900;src:url(data:font/woff2;base64,"
    f"{base64.b64encode((AQUI / 'visual' / arq).read_bytes()).decode()}) format('woff2')}}"
    for nome, arq in (("Outfit", "outfit.woff2"), ("Inter", "inter.woff2"), ("'Geist Mono'", "geist-mono.woff2")))
pagina = (pagina.replace("%%FONTES%%", fontes).replace("%%DADOS%%", json.dumps(dados, separators=(",", ":")))
          .replace("%%PONTOS%%", (AQUI / "visual" / "pontos.js").read_text(encoding="utf-8"))
          .replace("%%JUNTAR%%", (AQUI / "visual" / "juntar.js").read_text(encoding="utf-8")))
(AQUI.parent / "simulador.html").write_text(pagina, encoding="utf-8", newline="\n")
print(f"simulador.html: {len(pagina) / 1024:.0f} KB")
