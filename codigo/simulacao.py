"""Taxa de retirada segura no Brasil - base de dados, simulações e validações.

Implementa a Seção 3 do roteiro (E2). Uso, a partir desta pasta:
    python baixar_dados.py      # baixa as séries públicas para dados/
    python simulacao.py         # gera resultados/resultados.json e resultados/base_mensal.csv

Convenções:
- saque no início de cada mês; retorno no fim do mês; tudo em valores reais (R$ de hoje);
- rebalanceamento no início de cada ano (a partir do 2º), antes da decisão da regra flexível;
- falha = primeiro mês em que o saldo, já descontado o imposto, não cobre o saque.
"""
import csv
import html
import json
import re
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
DADOS, SAIDA = AQUI / "dados", AQUI / "resultados"
INICIO, FIM = "1994-07", "2026-10"
TAXAS = np.round(np.arange(20, 81) / 1000, 4)          # 2,0% a 8,0%, passo de 0,1 p.p.
PESOS = [0, 25, 50, 75, 100]                           # % em ações
HORIZONTES = [30, 40, 50]
N, SEMENTE, BLOCO = 10_000, 20261207, 12
IR, CUSTO = 0.15, 0.005


# ---------------------------------------------------------------- base de dados
def meses(ini, fim):
    a, m = map(int, ini.split("-"))
    while f"{a}-{m:02d}" <= fim:
        yield f"{a}-{m:02d}"
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


def sgs(nome):
    d = json.loads((DADOS / nome).read_text(encoding="utf-8"))
    return {f"{r['data'][6:]}-{r['data'][3:5]}": float(r["valor"]) / 100 for r in d}


def fechamento_ibov():
    ult = {}
    obs = json.loads((DADOS / "ibov_ipea.json").read_text(encoding="utf-8"))["value"]
    for r in sorted(obs, key=lambda r: r["VALDATA"]):
        if r["VALVALOR"] is not None:
            ult[r["VALDATA"][:7]] = r["VALVALOR"]
    return ult


def fechamento_anbima(nome):
    xml = zipfile.ZipFile(DADOS / nome).read("xl/worksheets/sheet1.xml").decode("utf-8")
    ult = {}
    obs = re.findall(r'<c r="B\d+"[^>]*><v>([\d.]+)</v></c><c r="C\d+"[^>]*><v>([\d.]+)</v>', xml)
    for d, v in sorted(obs, key=lambda o: float(o[0])):
        ult[(date(1899, 12, 30) + timedelta(days=int(float(d)))).isoformat()[:7]] = float(v)
    return ult


def retornos(fech, ms):
    todos = list(meses("1994-06", FIM))
    ant = {m: todos[i - 1] for i, m in enumerate(todos) if i}
    return np.array([fech[m] / fech[ant[m]] - 1 for m in ms])


def montar_base():
    ms = list(meses(INICIO, FIM))
    ipca, selic = sgs("ipca_sgs433.json"), sgs("selic_sgs4390.json")
    b = {"mes": ms, "ipca": np.array([ipca[m] for m in ms]), "selic": np.array([selic[m] for m in ms]),
         "ibov": retornos(fechamento_ibov(), ms)}
    return b


def real(nominal, infl):
    return (1 + nominal) / (1 + infl) - 1


def aa(r):
    """média geométrica anualizada de retornos mensais"""
    return float(np.prod(1 + r) ** (12 / len(r)) - 1)


# ------------------------------------------------------------------- simulação
def sortear(n_obs, t, n=N, bloco=BLOCO, semente=SEMENTE):
    """bootstrap estacionário (Politis e Romano, 1994), circular"""
    g = np.random.default_rng(semente)
    novo = g.random((n, t)) < 1 / bloco
    novo[:, 0] = True
    ini = g.integers(0, n_obs, (n, t))
    idx = np.empty((n, t), dtype=np.int32)
    atual = ini[:, 0]
    for k in range(t):
        atual = np.where(novo[:, k], ini[:, k], (atual + 1) % n_obs)
        idx[:, k] = atual
    return idx


def simular(idx, acoes, rf, infl, w, taxas=TAXAS, **kw):
    """Roda a grade em lotes pequenos de taxas (os vetores cabem no cache do processador)."""
    p = [_simular(idx, acoes, rf, infl, w, taxas[i:i + 2], **kw) for i in range(0, len(taxas), 2)]
    return {"falha": np.concatenate([x["falha"] for x in p]),
            "pct": np.concatenate([x["pct"] for x in p], axis=-1) if len(p[0]["pct"]) else [],
            "gasto": {h: {k: np.concatenate([x["gasto"][h][k] for x in p]) for k in g} for h, g in p[0]["gasto"].items()}}


def _simular(idx, acoes, rf, infl, w, taxas, ir=0.0, custo=0.0, flexivel=False, trilha=False):
    """Patrimônio inicial = 1. Devolve o mês da falha (T se não houve) e estatísticas opcionais."""
    n, t = idx.shape
    nt = len(taxas)
    tx = np.asarray(taxas)[:, None]
    va, vf = np.full((nt, n), float(w)), np.full((nt, n), 1.0 - w)      # valor real de cada posição
    ca, cf = va.copy(), vf.copy()                               # custo de aquisição (em R$ de hoje)
    saque = np.repeat(tx / 12, n, axis=1)
    falha = np.full((nt, n), t, dtype=np.int32)
    vivo = np.ones((nt, n), bool)
    fc = (1 - custo) ** (1 / 12)
    pct, gasto = [], {}
    soma, menor = np.zeros((nt, n)), np.ones((nt, n))

    def aliq(v, c):                                             # imposto por real vendido
        return ir * np.maximum(0.0, 1 - np.divide(c, v, out=np.ones_like(v), where=v > 0))

    for k in range(t):
        if k and k % 12 == 0:
            if 0 < w < 1:                                       # rebalanceamento anual
                tot = va + vf
                ga, gf = aliq(va, ca), aliq(vf, cf)
                xa = np.maximum(0, va - w * tot) / (1 - w * ga)            # vende ações
                xf = np.maximum(0, vf - (1 - w) * tot) / (1 - (1 - w) * gf)  # vende renda fixa
                pa = np.divide(xa, va, out=np.zeros_like(va), where=va > 0)
                pf = np.divide(xf, vf, out=np.zeros_like(vf), where=vf > 0)
                ca, cf = ca * (1 - pa) + xf * (1 - gf), cf * (1 - pf) + xa * (1 - ga)
                va, vf = va - xa + xf * (1 - gf), vf - xf + xa * (1 - ga)
            if flexivel:
                tot = va + vf
                atual = np.divide(12 * saque, tot, out=np.zeros_like(tot), where=tot > 0)
                saque = np.where(vivo & (atual > 1.2 * tx), 0.9 * saque,
                                 np.where(vivo & (atual < 0.8 * tx), 1.1 * saque, saque))
        liquido = va * (1 - aliq(va, ca)) + vf * (1 - aliq(vf, cf)) if ir else va + vf
        quebra = vivo & (liquido < saque * (1 - 1e-12))
        falha[quebra] = k
        vivo &= ~quebra
        f = np.where(vivo, np.minimum(1.0, np.divide(saque, liquido, out=np.ones_like(saque), where=liquido > 0)), 1.0)
        if flexivel:
            pago = np.where(vivo, saque, 0.0)
            soma += pago
            menor = np.minimum(menor, pago / (tx / 12))
        i = idx[:, k]
        defl = 1 / (1 + infl[i])
        ca, cf = ca * (1 - f) * defl, cf * (1 - f) * defl
        va, vf = va * (1 - f) * (1 + acoes[i]) * fc, vf * (1 - f) * (1 + rf[i]) * fc
        if (k + 1) % 12 == 0:
            if trilha:
                pct.append(np.percentile(va + vf, [5, 50, 95], axis=1))
            if flexivel and (k + 1) // 12 in HORIZONTES:
                medio = soma / (k + 1) / (tx / 12)
                gasto[(k + 1) // 12] = {"medio": np.median(medio, axis=1), "menor_mediana": np.median(menor, axis=1),
                                        "menor_p5": np.percentile(menor, 5, axis=1)}
    return {"falha": falha, "pct": np.array(pct), "gasto": gasto}


def sucessos(falha, anos):
    return (falha >= 12 * anos).sum(axis=1)


def segura(suc, n=N, limite=0.05):
    """maior taxa testada que atende ao critério"""
    ok = np.flatnonzero(suc >= round((1 - limite) * n))
    return float(TAXAS[ok[-1]]) if len(ok) else None


# ------------------------------------------------------------------- cenários
def tarefa(a):
    nome, idx_args, series, w, kw = a
    res = simular(sortear(*idx_args), *series, w / 100, **kw)
    out = {"nome": nome, "w": w, "suc": {h: sucessos(res["falha"], h) for h in HORIZONTES if 12 * h <= idx_args[1]}}
    if len(res["pct"]):
        out["pct"] = res["pct"]
    out["gasto"] = res["gasto"]
    return out


def fred(nome):
    return {r[0][:7]: float(r[1]) for r in list(csv.reader(open(DADOS / nome)))[1:] if r[1] not in ("", ".")}


def damodaran():
    """Retornos anuais nos EUA: ano -> (S&P 500 com dividendos, títulos corporativos Baa)."""
    tab = {}
    for r in re.findall(r"<tr.*?</tr>", (DADOS / "damodaran.html").read_text(encoding="latin-1"), re.S):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", "", x))).strip() for x in re.findall(r"<td.*?</td>", r, re.S)]
        if c and re.fullmatch(r"\d{4}", c[0]):
            tab[int(c[0])] = (float(c[1].strip("%")) / 100, float(c[5].strip("%")) / 100)
    return tab


def brasil_eua(b, ini=2000, fim=2025):
    """Comparação da peça 3 (Figura 1 do roteiro): juro real, inflação e oscilação da bolsa, em % ao ano."""
    anos, n = range(ini, fim + 1), fim - ini + 1
    do_ano = lambda a: np.array([m[:4] == str(a) for m in b["mes"]])
    per = np.array([ini <= int(m[:4]) <= fim for m in b["mes"]])
    rf, ac = real(b["selic"], b["ipca"]), real(b["ibov"], b["ipca"])
    cpi, ff, sp = fred("cpi_fred.csv"), fred("fedfunds_fred.csv"), damodaran()
    infl = np.array([cpi[f"{a}-12"] / cpi[f"{a - 1}-12"] - 1 for a in anos])
    juro = np.prod([1 + np.mean([ff[f"{a}-{m:02d}"] for m in range(1, 13)]) / 100 for a in anos]) ** (1 / n)
    dp = lambda r: float(np.std(r, ddof=1))
    return {"periodo": [ini, fim],
            "brasil": {"juro_real": aa(rf[per]), "inflacao": aa(b["ipca"][per]),
                       "dp_bolsa": dp([np.prod(1 + ac[do_ano(a)]) - 1 for a in anos])},
            "eua": {"juro_real": float(juro / np.prod(1 + infl) ** (1 / n) - 1), "inflacao": float(np.prod(1 + infl) ** (1 / n) - 1),
                    "dp_bolsa": dp([(1 + sp[a][0]) / (1 + i) - 1 for a, i in zip(anos, infl)])}}


def validar_trinity():
    """Janelas anuais de 30 anos, 1928-1995, 50% S&P 500 + 50% títulos Baa, saque real inicial de 4%."""
    tab, cpi = damodaran(), fred("cpi_fred.csv")
    ok = tot = 0
    falhas = []
    for a0 in range(1928, 1995 - 30 + 2):
        v = 1.0
        bom = True
        for a in range(a0, a0 + 30):
            if v < 0.04:
                bom = False
                break
            infl = cpi[f"{a}-12"] / cpi[f"{a - 1}-12"]
            v = (v - 0.04) * (1 + (tab[a][0] + tab[a][1]) / 2) / infl
        ok, tot = ok + bom, tot + 1
        if not bom:
            falhas.append(a0)
    return {"janelas": tot, "sucessos": ok, "inicios_com_falha": falhas}


def main():
    SAIDA.mkdir(exist_ok=True)
    b = montar_base()
    n = len(b["mes"])
    assert n == 388, n
    ac, rf, pi = real(b["ibov"], b["ipca"]), real(b["selic"], b["ipca"]), b["ipca"]
    with open(SAIDA / "base_mensal.csv", "w", newline="", encoding="utf-8") as f:
        e = csv.writer(f)
        e.writerow(["mes", "ipca", "selic_nominal", "ibov_nominal", "selic_real", "ibov_real"])
        for i, m in enumerate(b["mes"]):
            e.writerow([m] + [f"{x[i]:.6f}" for x in (pi, b["selic"], b["ibov"], rf, ac)])

    R = {"periodo": [INICIO, FIM], "n_meses": n, "taxas": TAXAS.tolist(),
         "descritivas": {"selic_real_aa": aa(rf), "ibov_real_aa": aa(ac), "ipca_aa": aa(pi),
                         "ibov_real_vol_aa": float(ac.std(ddof=1) * 12 ** .5),
                         "selic_real_por_periodo": {p: aa(rf[[p[:4] <= m[:4] <= p[5:] for m in b["mes"]]])
                                                    for p in ("1994-1999", "2000-2009", "2010-2019", "2020-2026", "2010-2026")}},
         "brasil_eua": brasil_eua(b)}

    # validações
    z = np.zeros(n)
    v0 = simular(np.zeros((1, 360), int), z, z, z, 0.5, taxas=[0.033, 0.034])["falha"][:, 0]
    R["validacao"] = {"retorno_zero": {"3,3% passa": bool(v0[0] == 360), "3,4% falha": bool(v0[1] < 360)},
                      "trinity": validar_trinity()}

    # simulação histórica: janelas móveis de 30 anos
    jan = np.array([np.arange(i, i + 360) for i in range(n - 360 + 1)])
    R["historica"] = {"n_janelas": len(jan), "sucessos": {}}
    for w in PESOS:
        for liq in (0, 1):
            s = sucessos(simular(jan, ac, rf, pi, w / 100, ir=IR * liq, custo=CUSTO * liq)["falha"], 30)
            R["historica"]["sucessos"][f"{w}|{'liq' if liq else 'bruto'}"] = s.tolist()

    base = (n, 600)
    T = []
    for w in PESOS:
        for liq in (0, 1):
            for flx in (0, 1):
                T.append((f"principal|{liq}|{flx}", base, (ac, rf, pi), w,
                          dict(ir=IR * liq, custo=CUSTO * liq, flexivel=bool(flx), trilha=True)))
        liq = dict(ir=IR, custo=CUSTO)
        for bl in (6, 24, 60):
            T.append((f"bloco{bl}", (n, 600, N, bl), (ac, rf, pi), w, liq))
        g = 1 + aa(rf)                                          # juro real médio 2 ou 4 p.p. menor
        for d in (2, 4):                                        # (4 p.p.: perto da média desde 2010)
            menor = (1 + rf) * ((g - d / 100) / g) ** (1 / 12) - 1
            for lq in (0, 1):
                for flx in (0, 1):
                    T.append((f"rf-{d}pp|{lq}|{flx}", base, (ac, menor, pi), w,
                              dict(ir=IR * lq, custo=CUSTO * lq, flexivel=bool(flx))))
            if d == 2:                                          # as duas hipóteses mais duras juntas
                T.append(("rf-2pp_bloco60", (n, 600, N, 60), (ac, menor, pi), w, liq))
        for c in (0.002, 0.010):
            T.append((f"custo{c}", base, (ac, rf, pi), w, dict(ir=IR, custo=c)))
        T.append(("so_ir", base, (ac, rf, pi), w, dict(ir=IR)))
        for a in (3, 10):                                       # mesmos retornos reais, inflação constante:
            const = np.full(n, (1 + a / 100) ** (1 / 12) - 1)   # isola o imposto sobre o ganho nominal
            T.append((f"inflacao{a}", base, (ac, rf, const), w, liq))

    # complementar: mesmo período para Selic, IRF-M e IMA-B (a partir do primeiro mês cheio do IMA-B)
    k0 = b["mes"].index("2003-10")
    ms = b["mes"][k0:]
    irf = real(retornos(fechamento_anbima("anbima_IRFM.xls"), ms), pi[k0:])
    imab = real(retornos(fechamento_anbima("anbima_IMAB.xls"), ms), pi[k0:])
    R["complementar_descritivas"] = {"inicio": ms[0], "n_meses": len(ms), "ibov": aa(ac[k0:])}
    for nome, s in (("selic", rf[k0:]), ("irfm", irf), ("imab", imab)):
        R["complementar_descritivas"][nome] = {"real_aa": aa(s), "vol_aa": float(s.std(ddof=1) * 12 ** .5)}
        for w in PESOS if nome == "selic" else (0, 25, 50):
            T.append((f"comp_{nome}", (len(ms), 600), (ac[k0:], s, pi[k0:]), w, dict(ir=IR, custo=CUSTO)))

    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(tarefa, T))

    R["principal"], R["sensibilidade"] = {}, {}
    for r in res:
        if r["nome"].startswith("principal"):
            _, liq, flx = r["nome"].split("|")
            R["principal"][f"{r['w']}|{liq}|{flx}"] = {
                "sucessos": {h: s.tolist() for h, s in r["suc"].items()},
                "segura": {h: {str(l): segura(s, limite=l) for l in (0.01, 0.05, 0.10)} for h, s in r["suc"].items()},
                "gasto": {h: {k: np.round(v, 4).tolist() for k, v in g.items()} for h, g in r["gasto"].items()},
                "pct": np.round(r["pct"], 5).tolist()}
        else:
            R["sensibilidade"].setdefault(r["nome"], {})[r["w"]] = {
                h: {"segura": segura(s), "sucessos_4%": int(s[20]), "sucessos": s.tolist()} for h, s in r["suc"].items()}
    (SAIDA / "resultados.json").write_text(json.dumps(R, ensure_ascii=False), encoding="utf-8")
    return R


if __name__ == "__main__":
    R = main()
    print(json.dumps({k: R[k] for k in ("descritivas", "brasil_eua", "complementar_descritivas", "validacao")}, indent=1, ensure_ascii=False))
    for k, v in R["principal"].items():
        print(k, {h: list(x.values()) for h, x in v["segura"].items()}, "4%:", [s[20] for s in v["sucessos"].values()])
    for k, v in R["historica"]["sucessos"].items():
        print("hist", k, "4%:", v[20], "maior 29/29:", max([TAXAS[i] for i, s in enumerate(v) if s == R["historica"]["n_janelas"]], default=None))
    for k, v in R["sensibilidade"].items():
        print(k, {w: [x["segura"] for x in d.values()] for w, d in v.items()}, "4%:", {w: [x["sucessos_4%"] for x in d.values()] for w, d in v.items()})
