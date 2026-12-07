"""Etapa 5: pagamentos do Garantia-Safra (Portal da Transparência).

Baixa os arquivos mensais de
  https://portaldatransparencia.gov.br/download-de-dados/garantia-safra
e agrega por município e mês (só Bahia).

Se o download automático falhar (o portal às vezes muda o endereço ou bloqueia
robôs), baixe os .zip pelo navegador e coloque em data/raw/garantia_safra/:
o script usa o que estiver lá.

Saída: data/processed/garantia_safra_ba.csv  (cod_ibge?, municipio, ano, mes, valor, beneficiarios)
"""
import io
import time
import zipfile

import pandas as pd
import requests

from config import ANO_FIM, PROCESSADOS, RAW_GARANTIA_SAFRA
from utils import achar_coluna, normalizar

URL = "https://portaldatransparencia.gov.br/download-de-dados/garantia-safra/{ano}{mes:02d}"
ANO_INICIO_GS = 2013  # início aproximado dos arquivos no portal


PAUSA_S = 15 # espera entre downloads, para o portal não bloquear


def baixar(ano: int, mes: int) -> int | None:
    """Baixa um mês. Devolve o código HTTP (None se já existia ou deu erro de rede)."""
    destino = RAW_GARANTIA_SAFRA / f"{ano}{mes:02d}_GarantiaSafra.zip"
    if destino.exists():
        return None
    try:
        r = requests.get(URL.format(ano=ano, mes=mes), timeout=60,
                         headers={"User-Agent": "Mozilla/5.0 (projeto de estudo)"})
    except requests.RequestException as e:
        print(f"  {ano}-{mes:02d}: erro de conexão ({e})")
        return None
    if r.ok and r.content[:2] == b"PK":
        destino.write_bytes(r.content)
        print(f"  {ano}-{mes:02d}: ok")
    else:
        print(f"  {ano}-{mes:02d}: sem arquivo (HTTP {r.status_code})")
    time.sleep(PAUSA_S)
    return r.status_code


def ler_zip(caminho) -> pd.DataFrame:
    with zipfile.ZipFile(caminho) as z:
        nome = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        df = pd.read_csv(io.BytesIO(z.read(nome)), sep=";", encoding="latin1", dtype=str)

    col_uf = achar_coluna(df, ["uf"])
    df = df[df[col_uf].map(normalizar) == "ba"]
    col_mun = achar_coluna(df, ["nome municipio", "municipio"])
    col_cod = achar_coluna(df, ["codigo municipio siafi", "codigo municipio", "cod municipio"], obrigatoria=False)
    col_mes = achar_coluna(df, ["mes referencia", "mes competencia", "mes"])
    col_valor = achar_coluna(df, ["valor"])

    valor = pd.to_numeric(df[col_valor].str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                          errors="coerce")
    ref = df[col_mes].str.replace(r"\D", "", regex=True)
    return pd.DataFrame({
        "cod_municipio_fonte": df[col_cod] if col_cod else pd.NA,
        "municipio": df[col_mun],
        "ano": pd.to_numeric(ref.str[:4], errors="coerce"),
        "mes": pd.to_numeric(ref.str[4:6], errors="coerce"),
        "valor": valor,
    })


def main():
    print("Baixando arquivos do Garantia-Safra...")
    bloqueios = 0
    for ano in range(ANO_INICIO_GS, ANO_FIM + 1):
        for mes in range(1, 13):
            status = baixar(ano, mes)
            bloqueios = bloqueios + 1 if status in (403, 405, 429) else 0
            if bloqueios >= 3:
                print("O portal está bloqueando os downloads. Espere algumas horas e rode de novo:\n"
                      "os meses já baixados ficam salvos e o script continua de onde parou.\n"
                      "Ou baixe os meses que faltam pelo navegador e coloque em data/raw/garantia_safra/.")
                break
        else:
            continue
        break

    arquivos = sorted(RAW_GARANTIA_SAFRA.glob("*.zip"))
    if not arquivos:
        raise SystemExit("Nenhum arquivo em data/raw/garantia_safra/. Baixe pelo navegador (veja o topo do script).")

    # Soma cada mês separado para não carregar milhões de linhas na memória
    agg = pd.concat(
        [ler_zip(p).groupby(["cod_municipio_fonte", "municipio", "ano", "mes"], dropna=False)
                   .agg(valor=("valor", "sum"), beneficiarios=("valor", "size"))
                   .reset_index()
         for p in arquivos],
        ignore_index=True,
    )
    agg.to_csv(PROCESSADOS / "garantia_safra_ba.csv", index=False)
    print(f"{len(agg)} linhas município × mês. Total pago: R$ {agg['valor'].sum():,.2f}")


if __name__ == "__main__":
    main()
