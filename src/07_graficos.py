"""Etapa 7: gráficos para o README e o LinkedIn.

Precisa da etapa 6. Saídas em outputs/figuras/ (PNG, 200 dpi).
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from config import LIMIAR_SECA, MESES_MIN_SECA, PROCESSADOS, RAIZ

FIG = RAIZ / "outputs" / "figuras"
FIG.mkdir(parents=True, exist_ok=True)

# Paleta (modo claro)
AZUL, LARANJA = "#257de0", "#f47230"
TINTA, TINTA2 = "#191919", "#666666"
GRADE, EIXO = "#e7e7e7", "#c2c2c2"
SEQ_AZUL = LinearSegmentedColormap.from_list("azul", ["#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])
SEQ_LARANJA = LinearSegmentedColormap.from_list("laranja", ["#fde2d2", "#f7a77d", "#f47230", "#a8420f"])

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"],
    "font.size": 11,
    "text.color": TINTA,
    "axes.labelcolor": TINTA2,
    "axes.edgecolor": EIXO,
    "xtick.color": TINTA2,
    "ytick.color": TINTA2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRADE,
    "grid.linewidth": 0.8,
    "figure.facecolor": "white",
})


def titulo(fig, texto, sub):
    fig.text(0.02, 0.97, texto, fontsize=15, fontweight="bold", va="top", color=TINTA)
    fig.text(0.02, 0.91, sub, fontsize=10.5, va="top", color=TINTA2)


def fonte(fig, texto):
    fig.text(0.02, 0.015, texto, fontsize=8.5, color=TINTA2)


def serie_anual(anual: pd.DataFrame):
    semi = anual[anual["semiarido"] == True]  # noqa: E712
    por_ano = semi.groupby("ano").agg(seca=("seca_spi", "mean"), decreto=("teve_decreto", "mean")) * 100

    fig, ax = plt.subplots(figsize=(11, 5.6))
    fig.subplots_adjust(top=0.80, bottom=0.12, left=0.07, right=0.88)
    ax.plot(por_ano.index, por_ano["seca"], color=AZUL, lw=2, marker="o", ms=4, label="Seca medida pela chuva (3+ meses com SPI-6 ≤ -1)")
    ax.plot(por_ano.index, por_ano["decreto"], color=LARANJA, lw=2, marker="o", ms=4, label="Decreto de estiagem/seca")
    ultimo = por_ano.index.max()
    ax.annotate("Seca medida", (ultimo, por_ano.loc[ultimo, "seca"]), xytext=(8, 0),
                textcoords="offset points", va="center", color=TINTA)
    ax.annotate("Decretos", (ultimo, por_ano.loc[ultimo, "decreto"]), xytext=(8, 0),
                textcoords="offset points", va="center", color=TINTA)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% dos municípios do semiárido")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=9.5)
    titulo(fig, "Seca medida × decretos no semiárido baiano",
           "Percentual de municípios do semiárido em cada ano com seca medida pela chuva e com decreto de estiagem ou seca")
    fonte(fig, "Fontes: CHIRPS (chuva), Atlas Digital de Desastres/MIDR (decretos), IBGE/SUDENE (semiárido). Elaboração própria.")
    fig.savefig(FIG / "01_seca_x_decreto_por_ano.png", dpi=200)
    plt.close(fig)
    return por_ano


def mapas(anual: pd.DataFrame):
    muni = gpd.read_file(PROCESSADOS / "municipios_ba.gpkg")
    por_mun = anual.groupby("cod_ibge").agg(anos_seca=("seca_spi", "sum"), anos_decreto=("teve_decreto", "sum")).reset_index()
    g = muni.merge(por_mun, on="cod_ibge", how="left")
    vmax = max(g["anos_seca"].max(), g["anos_decreto"].max())

    fig, axes = plt.subplots(1, 2, figsize=(12, 6.8))
    fig.subplots_adjust(top=0.84, bottom=0.06, left=0.01, right=0.99, wspace=0.02)
    for ax, col, cmap, nome in [
        (axes[0], "anos_seca", SEQ_AZUL, "Anos com seca medida (3+ meses com SPI-6 ≤ -1)"),
        (axes[1], "anos_decreto", SEQ_LARANJA, "Anos com decreto de estiagem/seca"),
    ]:
        g.plot(column=col, cmap=cmap, vmin=0, vmax=vmax, ax=ax, edgecolor="white", linewidth=0.2,
               legend=True, legend_kwds={"shrink": 0.55, "label": "nº de anos"})
        g[g["semiarido"] == True].dissolve().boundary.plot(ax=ax, color=TINTA, linewidth=0.8)  # noqa: E712
        ax.set_title(nome, fontsize=11.5, color=TINTA, loc="left")
        ax.set_axis_off()
    ini, fim = int(anual["ano"].min()), int(anual["ano"].max())
    titulo(fig, "Onde a seca acontece e onde ela é decretada",
           f"Bahia, {ini}–{fim}. Contorno preto: semiárido (delimitação 2022)")
    fonte(fig, "Fontes: CHIRPS, Atlas Digital de Desastres/MIDR, IBGE. Elaboração própria.")
    fig.savefig(FIG / "02_mapas_seca_e_decreto.png", dpi=200)
    plt.close(fig)


def matriz(anual: pd.DataFrame):
    semi = anual[anual["semiarido"] == True]  # noqa: E712
    tab = pd.crosstab(semi["seca_spi"], semi["teve_decreto"])
    total = tab.values.sum()
    rot = {(True, True): "Seca com decreto", (True, False): "Seca sem decreto",
           (False, True): "Decreto sem seca", (False, False): "Nem seca, nem decreto"}
    linhas = [(rot[(s, d)], int(tab.loc[s, d]) if s in tab.index and d in tab.columns else 0)
              for s, d in rot]
    df = pd.DataFrame(linhas, columns=["grupo", "n"])
    df["pct"] = df["n"] / total * 100
    df.to_csv(PROCESSADOS / "resumo_quatro_grupos.csv", index=False)

    fig, ax = plt.subplots(figsize=(10, 4.6))
    fig.subplots_adjust(top=0.74, bottom=0.12, left=0.24, right=0.95)
    ax.barh(df["grupo"][::-1], df["pct"][::-1], color=AZUL, height=0.55)
    for y, (p, n) in enumerate(zip(df["pct"][::-1], df["n"][::-1])):
        ax.text(p + 0.8, y, f"{p:.0f}%  ({n} município-anos)", va="center", color=TINTA, fontsize=10)
    ax.set_xlim(0, df["pct"].max() * 1.35)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", visible=False)
    titulo(fig, "O decreto acompanha a seca?",
           f"Municípios do semiárido baiano × anos ({int(semi['ano'].min())}–{int(semi['ano'].max())}), "
           f"seca = {MESES_MIN_SECA}+ meses no ano com SPI-6 ≤ {LIMIAR_SECA:g}")
    fonte(fig, "Fontes: CHIRPS, Atlas Digital de Desastres/MIDR. Elaboração própria.")
    fig.savefig(FIG / "03_quatro_grupos.png", dpi=200)
    plt.close(fig)
    return df


def main():
    anual = pd.read_csv(PROCESSADOS / "matriz_seca_x_decreto.csv")
    por_ano = serie_anual(anual)
    mapas(anual)
    grupos = matriz(anual)
    print(grupos.to_string(index=False))
    print("\nPor ano (% dos municípios do semiárido):")
    print(por_ano.round(0).astype(int).to_string())
    print(f"\nFiguras em {FIG}")


if __name__ == "__main__":
    main()
