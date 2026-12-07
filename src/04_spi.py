"""Etapa 4: SPI (Índice de Precipitação Padronizado) por município.

Método padrão (McKee et al., 1993):
  1. Soma a chuva em janelas móveis de k meses.
  2. Para cada mês do calendário, ajusta uma distribuição gama aos totais
     do período de referência (com tratamento de zeros).
  3. Converte a probabilidade acumulada para a normal padrão.

SPI <= -1 seca moderada | <= -1,5 severa | <= -2 extrema.

Precisa da etapa 3. Saída: data/processed/spi_ba.csv
"""
import numpy as np
import pandas as pd
from scipy import stats

from config import ESCALAS_SPI, PROCESSADOS, REF_FIM, REF_INICIO


def spi_serie(chuva: pd.Series, anos: pd.Series, meses: pd.Series, escala: int) -> np.ndarray:
    acumulado = chuva.rolling(escala, min_periods=escala).sum().to_numpy()
    resultado = np.full(len(acumulado), np.nan)
    ref = (anos >= REF_INICIO) & (anos <= REF_FIM)

    for m in range(1, 13):
        idx = (meses == m).to_numpy()
        base = acumulado[idx & ref.to_numpy()]
        base = base[~np.isnan(base)]
        if len(base) < 20:
            continue
        q_zero = np.mean(base == 0)
        positivos = base[base > 0]
        if len(positivos) < 10:
            continue
        a, loc, escala_g = stats.gamma.fit(positivos, floc=0)

        valores = acumulado[idx]
        prob = q_zero + (1 - q_zero) * stats.gamma.cdf(valores, a, loc=loc, scale=escala_g)
        prob = np.clip(prob, 1e-6, 1 - 1e-6)
        resultado[idx] = np.where(np.isnan(valores), np.nan, stats.norm.ppf(prob))
    return resultado


def main():
    chuva = pd.read_csv(PROCESSADOS / "chuva_mensal_ba.csv").sort_values(["cod_ibge", "ano", "mes"])
    partes = []
    for cod, g in chuva.groupby("cod_ibge"):
        g = g.reset_index(drop=True).copy()
        for k in ESCALAS_SPI:
            g[f"spi_{k}"] = spi_serie(g["chuva_mm"], g["ano"], g["mes"], k)
        partes.append(g)

    spi = pd.concat(partes, ignore_index=True)
    spi.to_csv(PROCESSADOS / "spi_ba.csv", index=False)
    print(f"SPI calculado para {spi['cod_ibge'].nunique()} municípios, escalas {ESCALAS_SPI}.")


if __name__ == "__main__":
    main()
