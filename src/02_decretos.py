"""Etapa 2: decretos/reconhecimentos de emergência por estiagem e seca.

Como baixar (manual, porque os portais não têm API estável):
  Opção A - Atlas Digital de Desastres no Brasil (atlasdigital.mdr.gov.br):
            baixe a série histórica e salve em data/raw/decretos/.
  Opção B - S2ID (s2id.mi.gov.br) > Relatórios > Reconhecimentos Realizados:
            filtre UF = BA, exporte e salve em data/raw/decretos/.

O script lê todos os .csv/.xlsx da pasta, procura as colunas pelo nome
e mantém só estiagem (COBRADE 1.4.1.1.0) e seca (1.4.1.2.0).

Saída: data/processed/decretos_seca_ba.csv  (cod_ibge, ano, mes, data, tipo)
"""
import re

import pandas as pd

from config import PROCESSADOS, RAW_DECRETOS
from utils import achar_coluna, ler_tabela, normalizar


def eh_seca(texto) -> bool:
    t = normalizar(texto)
    digitos = re.sub(r"\D", "", t)
    return "estiagem" in t or re.search(r"\bseca\b", t) is not None or digitos.startswith(("14110", "14120"))


def processar(caminho) -> pd.DataFrame:
    df = ler_tabela(caminho)
    # Planilhas exportadas às vezes têm linhas de título antes do cabeçalho
    if not any("ibge" in normalizar(c) or "municipio" in normalizar(c) for c in df.columns):
        for i in range(min(15, len(df))):
            linha = [normalizar(v) for v in df.iloc[i].tolist()]
            if any("ibge" in v or "municipio" in v for v in linha):
                df.columns = df.iloc[i]
                df = df.iloc[i + 1:]
                break

    col_uf = achar_coluna(df, ["uf"], obrigatoria=False)
    col_ibge = achar_coluna(df, ["cod_ibge", "codigo ibge", "cod. ibge", "ibge", "geocodigo"])
    col_data = achar_coluna(df, ["data do evento", "data_evento", "data_ocorrencia", "data registro", "data"])
    col_tipo = achar_coluna(df, ["cobrade", "desastre", "tipologia", "evento"])
    col_sit = achar_coluna(df, ["status", "situacao", "tipo de reconhecimento", "reconhecimento", "se/ecp"], obrigatoria=False)
    col_afet = achar_coluna(df, ["afetados_seca", "afetados seca"], obrigatoria=False)

    if col_uf:
        df = df[df[col_uf].map(normalizar).isin(["ba", "bahia"])]
    df = df[df[col_tipo].map(eh_seca)]

    out = pd.DataFrame({
        "cod_ibge": pd.to_numeric(df[col_ibge], errors="coerce"),
        "data": pd.to_datetime(df[col_data], errors="coerce", dayfirst=True),
        "tipo": df[col_tipo].astype(str),
        "situacao": df[col_sit].astype(str) if col_sit else pd.NA,
        "afetados": pd.to_numeric(df[col_afet], errors="coerce") if col_afet else pd.NA,
        "arquivo": caminho.name,
    }).dropna(subset=["cod_ibge", "data"])
    out["cod_ibge"] = out["cod_ibge"].astype(int)
    return out


def main():
    arquivos = [p for p in RAW_DECRETOS.iterdir() if p.suffix.lower() in (".csv", ".xlsx", ".xls")]
    if not arquivos:
        raise SystemExit("Coloque os arquivos do Atlas Digital ou do S2ID em data/raw/decretos/ (veja o topo do script).")

    df = pd.concat([processar(p) for p in arquivos], ignore_index=True)
    # Código de 6 dígitos -> 7 dígitos é resolvido na etapa de junção (06_painel.py)
    df = df[df["cod_ibge"].astype(str).str.startswith("29")]
    df["ano"] = df["data"].dt.year
    df["mes"] = df["data"].dt.month
    df = df.drop_duplicates(subset=["cod_ibge", "data", "tipo"])

    df.to_csv(PROCESSADOS / "decretos_seca_ba.csv", index=False)
    print(f"{len(df)} decretos de seca/estiagem em {df['cod_ibge'].nunique()} municípios "
          f"({df['ano'].min()}–{df['ano'].max()}).")


if __name__ == "__main__":
    main()
