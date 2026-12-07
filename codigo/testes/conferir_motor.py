"""Confere simulacao.py com uma implementação independente: escalar, em valores nominais, trajetória a trajetória."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import simulacao as s

b = s.montar_base()
ac, rf, pi = s.real(b["ibov"], b["ipca"]), s.real(b["selic"], b["ipca"]), b["ipca"]
ix = s.sortear(388, 600, n=40, semente=7)


def lento(path, w, tau, ir, c, flex):
    P, S, tr = 1.0, tau / 12, []
    A, C, W = [float(w), 1.0 - w], [float(w), 1.0 - w], [w, 1 - w]

    def vender(j, x):
        if A[j] <= 0:
            return 0.0
        g = max(0, x * (1 - C[j] / A[j]))
        C[j] *= 1 - x / A[j]
        A[j] -= x
        return x - ir * g

    for k, i in enumerate(path):
        if k and k % 12 == 0:
            if 0 < w < 1:
                T = sum(A)
                j = 0 if A[0] > w * T else 1
                lo, hi = 0.0, A[j]
                for _ in range(80):  # bissecção: peso-alvo depois do imposto
                    x = (lo + hi) / 2
                    g = ir * max(0, x * (1 - C[j] / A[j]))
                    lo, hi = (x, hi) if A[j] - x > W[j] * (T - g) else (lo, x)
                liq = vender(j, x)
                A[1 - j] += liq
                C[1 - j] += liq
            if flex:
                r = 12 * S * P / sum(A)
                S *= 0.9 if r > 1.2 * tau else 1.1 if r < 0.8 * tau else 1
        cheio = sum(A[j] - ir * max(0, A[j] - C[j]) for j in (0, 1))
        if cheio < S * P:
            return k, tr + [0] * (50 - len(tr))
        f = S * P / cheio
        assert abs(sum(vender(j, A[j] * f) for j in (0, 1)) - S * P) < 1e-9 * max(1, P)
        A[0] *= (1 + b["ibov"][i]) * (1 - c) ** (1 / 12)
        A[1] *= (1 + b["selic"][i]) * (1 - c) ** (1 / 12)
        P *= 1 + pi[i]
        if k % 12 == 11:
            tr.append(sum(A) / P)
    return 600, tr


maior, tx = 0, np.array([0.04, 0.065])
for w in (0, 0.5, 1):
    for liq in (0, 1):
        for fl in (0, 1):
            r = s.simular(ix, ac, rf, pi, w, taxas=tx, ir=0.15 * liq, custo=0.005 * liq, flexivel=bool(fl), trilha=True)
            for q, t in enumerate(tx):
                L = [lento(p, w, t, 0.15 * liq, 0.005 * liq, fl) for p in ix]
                assert [x[0] for x in L] == r["falha"][q].tolist(), (w, liq, fl, t)
                ref = np.percentile(np.array([x[1] for x in L]), [5, 50, 95], axis=0).T
                maior = max(maior, np.max(np.abs(ref - r["pct"][:, :, q]) / (1 + ref)))
print(f"meses de falha idênticos em 960 trajetórias; maior diferença relativa nos percentis: {maior:.1e}")
