"""Confere a conta do modo "Juntar dinheiro" (visual/juntar.js) com uma segunda implementação: mês a mês, em valores nominais.

1. Mesmas trajetórias, sem mistura: o número de sucessos tem de ser idêntico.
2. Quem já vai parar (sem guardar mais nada), comparado com a grade do simulacao.py, que sorteia de outro jeito.
Precisa de Node.
"""
import csv
import json
import subprocess
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parents[1]
L = list(csv.DictReader(open(AQUI / "resultados" / "base_mensal.csv", encoding="utf-8")))
B = {k: [float(x[c]) for x in L] for k, c in (("ipca", "ipca"), ("selic", "selic_nominal"), ("ibov", "ibov_nominal"))}
JS = (AQUI / "visual" / "juntar.js").read_text(encoding="utf-8")


def node(codigo, entrada):
    prog = JS + "\nconst E=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify((" + codigo + ")(E)))"
    return json.loads(subprocess.run(["node", "-e", prog], input=json.dumps(entrada), capture_output=True, text=True, check=True).stdout)


ipca, selic, ibov = (np.array(B[k]) for k in ("ipca", "selic", "ibov"))
n_obs = len(ipca)
g = np.prod((1 + selic) / (1 + ipca)) ** (12 / n_obs)


def lento(idx, o, M):
    """carteira em reais correntes, com custo de aquisição total; devolve quantas trajetórias chegam ao fim"""
    ir, fee = 0.15 * o["liq"], (1 - 0.005 * o["liq"]) ** (1 / 12)
    rf = (1 + selic) * ((g - o["menos"] / 100) / g) ** (1 / 12)
    ret = (o["w"] * (1 + ibov) + (1 - o["w"]) * rf) * fee
    n = len(idx)
    V, C, P, vivo = np.full(n, float(o["Z"])), np.full(n, float(o["Z"])), np.ones(n), np.ones(n, bool)
    for k in range(o["n"] + o["t"]):
        if k < o["n"]:
            V, C = V + M * P, C + M * P
        else:
            aliq = ir * np.maximum(0, 1 - np.divide(C, V, out=np.ones(n), where=V > 0))
            bruto = o["G"] * P / (1 - aliq)
            vivo &= bruto <= V * (1 + 1e-12)
            f = np.where(vivo, np.minimum(1, np.divide(bruto, V, out=np.ones(n), where=V > 0)), 1)
            V, C = V * (1 - f), C * (1 - f)
        V, P = V * ret[idx[:, k]], P * (1 + ipca[idx[:, k]])
    return int(vivo.sum())


PLANOS = [dict(w=w, liq=l, menos=m, n=n, t=t, Z=Z, M=M, G=G)
          for w, l, m, n, t, Z, M, G in ((0, 1, 2, 480, 360, 0, 300, 2000), (0, 1, 4, 480, 360, 5000, 500, 2000), (0, 0, 0, 240, 480, 20000, 800, 3000),
                                         (.25, 1, 2, 420, 300, 1000, 400, 1500), (.5, 1, 0, 360, 360, 0, 600, 1500), (1, 1, 0, 540, 300, 10000, 700, 1000),
                                         (0, 1, 2, 12, 600, 400000, 100, 1200), (0, 1, 2, 120, 360, 900000, 0, 3000))]
sorteio = node("E=>Array.from({length:JUNTAR.N},(_,i)=>{const f=JUNTAR.sorteio(i,E.nb);return Array.from({length:E.t},f)})", {"nb": n_obs, "t": 912})
IX = np.array(sorteio)
saltos = np.mean(IX[:, 1:] != (IX[:, :-1] + 1) % n_obs)
print(f"sorteio: média dos índices {IX.mean():.1f} (esperado {(n_obs - 1) / 2}); blocos de {1 / saltos:.2f} meses em média")
R = node("E=>E.P.map(o=>JUNTAR.simular(E.B,o))", {"B": B, "P": PLANOS})
for o, r in zip(PLANOS, R):
    a, M = lento(IX, o, o["M"]), r["guardar"][0]
    assert a == r["sucessos"], (o, a, r["sucessos"])
    # o valor sugerido tem de passar no teste, e um pouco menos não pode passar
    assert lento(IX, o, M + .01) >= 4750 and (M == 0 or lento(IX, o, M * .999 - .01) < 4750), (o, M)
    assert lento(IX, {**o, "G": r["teto"] * .999999}, o["M"]) >= 4750 > lento(IX, {**o, "G": r["teto"] * 1.001}, o["M"]), o
    print(o, "sucessos", a, "guardar", round(M, 2), "teto", round(r["teto"], 2))

grade = json.loads((AQUI / "resultados" / "resultados.json").read_text(encoding="utf-8"))
P, ref = [], []
for j, menos in enumerate((0, 2, 4)):
    for w in (0, 25, 50, 75, 100):
        for h in (30, 50):
            for k in (10, 20, 35):
                s = grade["principal"][f"{w}|1|0"]["sucessos"][str(h)] if not j else grade["sensibilidade"][f"rf-{menos}pp|1|0"][str(w)][str(h)]["sucessos"]
                P.append(dict(w=w / 100, liq=1, menos=menos, n=0, t=12 * h, Z=1200, M=0, G=(20 + k) / 10, atrasos=[]))
                ref.append((s[k] / 100, menos, w, h, (20 + k) / 10))
R = node("E=>E.P.map(o=>JUNTAR.simular(E.B,o).sucessos/50)", {"B": B, "P": P})
d = [(r - x[0], *x) for r, x in zip(R, ref)]
for w in (0, 25, 50, 75, 100):
    e = [x[0] for x in d if x[3] == w]
    print(f"{w}% na bolsa, contra a grade: diferença média {np.mean(e):+.2f}, maior {max(e, key=abs):+.2f} em 100 pessoas")
