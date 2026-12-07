"""Funções auxiliares usadas pelos scripts."""
import unicodedata

import pandas as pd


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e sem espaços extras (para comparar nomes)."""
    if pd.isna(texto):
        return ""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.lower().split())


def achar_coluna(df: pd.DataFrame, candidatos: list[str], obrigatoria: bool = True):
    """Encontra a primeira coluna cujo nome normalizado contém um dos candidatos.

    As fontes públicas mudam o nome das colunas com frequência, então os
    scripts procuram por trechos do nome em vez de nomes exatos.
    """
    colunas = {normalizar(c): c for c in df.columns}
    for cand in candidatos:
        cand = normalizar(cand)
        for norm, original in colunas.items():
            if cand in norm:
                return original
    if obrigatoria:
        raise KeyError(
            f"Nenhuma coluna parecida com {candidatos}. "
            f"Colunas disponíveis: {list(df.columns)}"
        )
    return None


def ler_tabela(caminho) -> pd.DataFrame:
    """Lê CSV (tentando separador e encoding comuns no governo) ou Excel."""
    caminho = str(caminho)
    if caminho.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(caminho)
    for enc in ("utf-8", "latin1"):
        for sep in (";", ","):
            try:
                df = pd.read_csv(caminho, sep=sep, encoding=enc, low_memory=False)
                if df.shape[1] > 1:
                    return df
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
    raise ValueError(f"Não consegui ler {caminho}")
