"""Baixa as séries públicas usadas no projeto para a pasta dados/."""
from pathlib import Path
from urllib.request import Request, urlopen

DADOS = Path(__file__).resolve().parent / "dados"
SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json&dataInicial=01/07/1994&dataFinal=31/10/2026"
ANBIMA = "https://s3-data-prd-use1-precos.s3.us-east-1.amazonaws.com/arquivos/indices-historico/{}-HISTORICO.xls"
FONTES = {
    "ipca_sgs433.json": SGS.format(433),                     # Banco Central: IPCA, % ao mês
    "selic_sgs4390.json": SGS.format(4390),                  # Banco Central: Selic acumulada no mês
    "ibov_ipea.json": "https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='GM366_IBVSP366')",
    "anbima_IMAB.xls": ANBIMA.format("IMAB"),
    "anbima_IRFM.xls": ANBIMA.format("IRFM"),
    "damodaran.html": "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html",
    "cpi_fred.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS",
    "fedfunds_fred.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FEDFUNDS",
}

if __name__ == "__main__":
    DADOS.mkdir(exist_ok=True)
    for nome, url in FONTES.items():
        dados = urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read()
        (DADOS / nome).write_bytes(dados)
        print(f"{nome}: {len(dados):,} bytes")
