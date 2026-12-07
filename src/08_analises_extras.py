"""Etapa 8: análises extras (sem Garantia-Safra), só para o semiárido baiano.

  04 - Tempo entre o início da seca e o decreto
  05 - Municípios que mais decretam × anos de seca medida
  06 - Reconhecimento federal: com seca × sem seca
  07 - Pessoas afetadas × intensidade da seca (2010+)
  08 - Mapa de calor município × ano
  09 - Em que mês os decretos saem × estação de chuvas

Precisa das etapas 2, 4 e 6. Saídas em outputs/figuras/.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from config import LIMIAR_SECA, MESES_MIN_SECA, PROCESSADOS, REF_FIM, REF_INICIO
from importlib import import_module

g = import_module("07_graficos")  # reaproveita estilo, cores e funções de título
AZUL, LARANJA, AQUA, CINZA_CEL = g.AZUL, g.LARANJA, "#00b894", "#e7e7e7"
TINTA, TINTA2, FIG = g.TINTA, g.TINTA2, g.FIG
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
FONTE = "Fontes: CHIRPS, Atlas Digital de Desastres/MIDR, IBGE. Elaboração própria."


# ----------------------------------------------------------------- dados

def carregar():
    painel = pd.read_csv(PROCESSADOS / "painel_municipio_mes.csv")
    painel = painel[painel["semiarido"] == True].sort_values(["cod_ibge", "ano", "mes"])  # noqa: E712
    semi = set(painel["cod_ibge"])

    dec = pd.read_csv(PROCESSADOS / "decretos_seca_ba.csv", parse_dates=["data"])
    dec = dec[dec["cod_ibge"].isin(semi)].copy()

    anual = pd.read_csv(PROCESSADOS / "matriz_seca_x_decreto.csv")
    anual = anual[anual["semiarido"] == True].sort_values(["cod_ibge", "ano"]).copy()  # noqa: E712
    # Critério flexível: seca no ano, no ano anterior ou seca longa (SPI-12)
    painel["m12"] = painel["spi_12"] <= LIMIAR_SECA
    s12 = painel.groupby(["cod_ibge", "ano"])["m12"].sum().rename("meses_spi12").reset_index()
    anual = anual.merge(s12, on=["cod_ibge", "ano"], how="left")
    anual["seca_ant"] = anual.groupby("cod_ibge")["seca_spi"].shift(1).fillna(False).astype(bool)
    anual["seca_flex"] = anual["seca_spi"] | anual["seca_ant"] | (anual["meses_spi12"] >= MESES_MIN_SECA)
    return painel, dec, anual


def populacao() -> pd.Series:
    url = "https://apisidra.ibge.gov.br/values/t/4714/n6/in%20n3%2029/v/93/p/2022"
    j = requests.get(url, timeout=60).json()[1:]
    return pd.Series({int(x["D1C"]): int(x["V"]) for x in j}, name="pop")


# ----------------------------------------------------------------- 04 tempo até o decreto

def tempo_ate_decreto(painel, dec):
    painel = painel.copy()
    painel["t"] = painel["ano"] * 12 + painel["mes"] - 1
    painel["seco"] = painel["spi_6"] <= LIMIAR_SECA
    painel["inicio"] = painel["seco"] & ~painel.groupby("cod_ibge")["seco"].shift(1, fill_value=False)
    inicios = {c: grp.loc[grp["inicio"], "t"].to_numpy() for c, grp in painel.groupby("cod_ibge")}

    dec = dec.copy()
    dec["t"] = dec["ano"] * 12 + dec["mes"] - 1
    defasagem = []
    for cod, t in zip(dec["cod_ibge"], dec["t"]):
        ini = inicios.get(cod, np.array([]))
        ini = ini[(ini <= t) & (ini >= t - 24)]
        defasagem.append(t - ini.max() if len(ini) else np.nan)
    dec["defasagem"] = defasagem
    dec["decada"] = (dec["ano"] // 10 * 10).astype(int).astype(str) + "s"

    sem_seca = dec["defasagem"].isna().mean() * 100
    com = dec.dropna(subset=["defasagem"])
    hist = com["defasagem"].value_counts().reindex(range(25), fill_value=0)
    por_dec = com.groupby("decada")["defasagem"].median()

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.4), gridspec_kw={"width_ratios": [2.2, 1]})
    fig.subplots_adjust(top=0.78, bottom=0.13, left=0.07, right=0.97, wspace=0.25)
    a1.bar(hist.index, hist.values, color=AZUL, width=0.8)
    a1.set_xlabel("meses entre o início da seca medida e o decreto")
    a1.set_ylabel("nº de decretos")
    a1.set_xticks(range(0, 25, 3))
    a1.grid(axis="x", visible=False)
    a1.set_title("Distribuição", loc="left", fontsize=11, color=TINTA)
    a2.bar(por_dec.index, por_dec.values, color=AZUL, width=0.6)
    for x, v in enumerate(por_dec.values):
        a2.text(x, v + 0.2, f"{v:.0f} meses", ha="center", color=TINTA, fontsize=10)
    a2.set_ylabel("mediana (meses)")
    a2.set_ylim(0, por_dec.max() * 1.3)
    a2.grid(axis="x", visible=False)
    a2.set_title("Mediana por década", loc="left", fontsize=11, color=TINTA)
    g.titulo(fig, "Quanto tempo o decreto demora depois que a seca começa?",
             f"Semiárido baiano, decretos de 1992–2025. {sem_seca:.0f}% dos decretos não tiveram início de seca "
             f"medida nos 24 meses anteriores (fora do gráfico)")
    g.fonte(fig, FONTE)
    fig.savefig(FIG / "04_tempo_ate_decreto.png", dpi=200)
    plt.close(fig)
    return {"mediana_geral": com["defasagem"].median(), "sem_seca_24m_pct": sem_seca,
            "mediana_por_decada": por_dec.round(1).to_dict()}


# ----------------------------------------------------------------- 05 ranking

def ranking(anual):
    r = (anual.groupby("municipio").agg(decreto=("teve_decreto", "sum"), seca=("seca_spi", "sum"))
              .sort_values(["decreto", "seca"], ascending=[False, True]).head(20).iloc[::-1])
    n_anos = anual["ano"].nunique()

    fig, ax = plt.subplots(figsize=(10, 8))
    fig.subplots_adjust(top=0.85, bottom=0.08, left=0.22, right=0.96)
    y = np.arange(len(r))
    ax.hlines(y, r["seca"], r["decreto"], color="#c2c2c2", lw=1.5, zorder=1)
    ax.scatter(r["seca"], y, color=AZUL, s=60, zorder=2, label="Anos com seca medida",
               edgecolor="white", linewidth=1.5)
    ax.scatter(r["decreto"], y, color=LARANJA, s=60, zorder=2, label="Anos com decreto",
               edgecolor="white", linewidth=1.5)
    ax.set_yticks(y, r.index)
    ax.set_xlim(0, n_anos)
    ax.set_xlabel(f"nº de anos (de {n_anos})")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=10)
    g.titulo(fig, "Os 20 municípios que mais decretaram seca",
             f"Semiárido baiano, 1992–2025. Seca medida = {MESES_MIN_SECA}+ meses no ano com SPI-6 ≤ {LIMIAR_SECA:g}")
    g.fonte(fig, FONTE)
    fig.savefig(FIG / "05_ranking_decretos.png", dpi=200)
    plt.close(fig)
    return r.iloc[::-1].head(5).to_dict("index")


# ----------------------------------------------------------------- 06 reconhecimento federal

def reconhecimento(dec, anual):
    rec = (dec.assign(rec=dec["situacao"].str.lower().str.startswith("reconhec"))
              .groupby(["cod_ibge", "ano"])["rec"].any().reset_index())
    d = rec.merge(anual[["cod_ibge", "ano", "seca_flex"]], on=["cod_ibge", "ano"], how="inner")
    # Antes de 2003 o Atlas marca tudo como "Registro" (o status não era registrado), então fica de fora
    d = d[d["ano"] >= 2003]
    d["periodo"] = pd.cut(d["ano"], [2002, 2011, 2025], labels=["2003–2011", "2012–2025"])
    tab = d.groupby(["periodo", "seca_flex"], observed=True)["rec"].mean().unstack() * 100
    n = d.groupby(["periodo", "seca_flex"], observed=True).size().unstack()

    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(top=0.78, bottom=0.12, left=0.08, right=0.97)
    x = np.arange(len(tab))
    w = 0.36
    for desloc, col, cor, nome in [(-w / 2, True, AZUL, "Com seca medida"), (w / 2, False, LARANJA, "Sem seca medida")]:
        b = ax.bar(x + desloc, tab[col], width=w - 0.02, color=cor, label=nome)
        for rect, v, nn in zip(b, tab[col], n[col]):
            ax.text(rect.get_x() + rect.get_width() / 2, v + 1.5, f"{v:.0f}%\n(n={nn})",
                    ha="center", va="bottom", fontsize=9, color=TINTA)
    ax.set_xticks(x, tab.index)
    ax.set_ylim(0, 115)
    ax.set_yticks(range(0, 101, 20))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylabel("% dos decretos reconhecidos pela União")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=10)
    g.titulo(fig, "O governo federal reconhece mais quando há seca?",
             "Semiárido baiano, 2003–2025. Seca medida = no ano, no ano anterior ou seca longa (SPI-12)")
    g.fonte(fig, FONTE)
    fig.savefig(FIG / "06_reconhecimento_federal.png", dpi=200)
    plt.close(fig)
    return tab.round(1).to_dict()


# ----------------------------------------------------------------- 07 pessoas afetadas

def afetados(painel, dec, pop):
    d = dec[(dec["ano"] >= 2010) & (dec["afetados"] > 0)].copy()
    d["pop"] = d["cod_ibge"].map(pop)
    d["pct_afetada"] = d["afetados"] / d["pop"] * 100
    d = d[d["pct_afetada"] <= 100]  # remove registros com mais afetados que habitantes

    p = painel[["cod_ibge", "ano", "mes", "spi_6"]].copy()
    p["t"] = p["ano"] * 12 + p["mes"] - 1
    p["spi6_min6"] = p.groupby("cod_ibge")["spi_6"].transform(lambda s: s.rolling(6, min_periods=1).min())
    d["t"] = d["ano"] * 12 + d["mes"] - 1
    d = d.merge(p[["cod_ibge", "t", "spi6_min6"]], on=["cod_ibge", "t"], how="left")
    rot = ["Sem seca\n(> -1)", "Moderada\n(-1 a -1,5)", "Severa\n(-1,5 a -2)", "Extrema\n(≤ -2)"]
    d["classe"] = pd.cut(d["spi6_min6"], [-np.inf, -2, -1.5, -1, np.inf], labels=rot[::-1], right=True)
    res = d.groupby("classe", observed=False)["pct_afetada"].agg(["median", "size"]).reindex(rot)

    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(top=0.78, bottom=0.16, left=0.09, right=0.97)
    b = ax.bar(res.index, res["median"], color=AZUL, width=0.55)
    for rect, v, nn in zip(b, res["median"], res["size"]):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 1, f"{v:.0f}%  (n={nn})", ha="center", color=TINTA, fontsize=10)
    ax.set_ylabel("mediana da população declarada afetada")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylim(0, res["median"].max() * 1.25)
    ax.set_xlabel("pior SPI-6 nos 6 meses até o decreto")
    ax.grid(axis="x", visible=False)
    g.titulo(fig, "Seca mais forte, mais gente afetada?",
             "Semiárido baiano, decretos 2010–2025 com afetados informados. Afetados ÷ população (Censo 2022)")
    g.fonte(fig, "Fontes: CHIRPS, Atlas Digital de Desastres/MIDR, IBGE (Censo 2022). Elaboração própria.")
    fig.savefig(FIG / "07_afetados_x_intensidade.png", dpi=200)
    plt.close(fig)
    return res.round(1).to_dict()


# ----------------------------------------------------------------- 08 mapa de calor

def mapa_calor(anual):
    a = anual.copy()
    a["cat"] = np.select(
        [a["seca_spi"] & a["teve_decreto"], a["seca_spi"] & ~a["teve_decreto"], ~a["seca_spi"] & a["teve_decreto"]],
        [0, 1, 2], default=3)
    m = a.pivot(index="cod_ibge", columns="ano", values="cat")
    ordem = (m == 2).sum(axis=1).add((m == 0).sum(axis=1) * 0.01).sort_values(ascending=False).index
    m = m.loc[ordem]

    cores = [AZUL, LARANJA, AQUA, CINZA_CEL]
    nomes = ["Seca com decreto", "Seca sem decreto", "Decreto sem seca", "Nem seca, nem decreto"]
    fig, ax = plt.subplots(figsize=(12, 9))
    fig.subplots_adjust(top=0.84, bottom=0.08, left=0.07, right=0.98)
    ax.imshow(m.values, aspect="auto", cmap=ListedColormap(cores), vmin=0, vmax=3, interpolation="nearest")
    anos = list(m.columns)
    ticks = [i for i, ano in enumerate(anos) if ano % 4 == 0]
    ax.set_xticks(ticks, [anos[i] for i in ticks])
    ax.set_yticks([])
    ax.set_ylabel(f"{len(m)} municípios do semiárido\n(no topo, os com mais decretos sem seca)")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(handles=[Patch(color=c, label=n) for c, n in zip(cores, nomes)], loc="lower left",
              bbox_to_anchor=(0, 1.0), ncol=4, frameon=False, fontsize=10)
    g.titulo(fig, "34 anos de seca e decretos, município por município",
             f"Semiárido baiano. Cada linha é um município, cada coluna um ano. "
             f"Seca = {MESES_MIN_SECA}+ meses com SPI-6 ≤ {LIMIAR_SECA:g}")
    g.fonte(fig, FONTE)
    fig.savefig(FIG / "08_mapa_calor_municipio_ano.png", dpi=200)
    plt.close(fig)


# ----------------------------------------------------------------- 09 mês dos decretos

def mes_decretos(painel, dec):
    ref = painel[painel["ano"].between(REF_INICIO, REF_FIM)]
    chuva = ref.groupby(["cod_ibge", "mes"])["chuva_mm"].mean().groupby("mes").mean()
    pct = dec["mes"].value_counts(normalize=True).reindex(range(1, 13), fill_value=0) * 100

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    fig.subplots_adjust(top=0.84, bottom=0.08, left=0.08, right=0.97, hspace=0.35)
    a1.bar(chuva.index, chuva.values, color=AZUL, width=0.7)
    a1.set_ylabel("chuva média (mm)")
    a1.set_title(f"Chuva média mensal ({REF_INICIO}–{REF_FIM})", loc="left", fontsize=11, color=TINTA)
    a2.bar(pct.index, pct.values, color=LARANJA, width=0.7)
    a2.set_ylabel("% dos decretos")
    a2.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    a2.set_title("Mês em que o decreto foi registrado (1992–2025)", loc="left", fontsize=11, color=TINTA)
    a2.set_xticks(range(1, 13), MESES)
    for a in (a1, a2):
        a.grid(axis="x", visible=False)
    g.titulo(fig, "Em que época do ano os decretos saem?",
             "Semiárido baiano: estação de chuvas × mês do decreto")
    g.fonte(fig, FONTE)
    fig.savefig(FIG / "09_mes_dos_decretos.png", dpi=200)
    plt.close(fig)
    return {"pct_decretos_por_mes": pct.round(1).to_dict(), "chuva_por_mes": chuva.round(0).to_dict()}


def main():
    painel, dec, anual = carregar()
    pop = populacao()
    print("04 tempo:", tempo_ate_decreto(painel, dec))
    print("05 ranking top5:", ranking(anual))
    print("06 reconhecimento (% reconhecidos):", reconhecimento(dec, anual))
    print("07 afetados (mediana %, n):", afetados(painel, dec, pop))
    mapa_calor(anual)
    print("09 meses:", mes_decretos(painel, dec))
    print(f"Figuras em {FIG}")


if __name__ == "__main__":
    main()
