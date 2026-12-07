"""Configurações centrais do projeto: caminhos, período e parâmetros."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "data"
BRUTOS = DADOS / "raw"
PROCESSADOS = DADOS / "processed"

# Subpastas de dados brutos
RAW_DECRETOS = BRUTOS / "decretos"          # arquivos baixados do Atlas Digital / S2ID
RAW_GARANTIA_SAFRA = BRUTOS / "garantia_safra"
RAW_SEMIARIDO = BRUTOS / "semiarido"        # lista de municípios do semiárido (SUDENE)

# Período de análise
ANO_INICIO = 1991
ANO_FIM = 2025

# Período de referência para ajustar o SPI (normal climatológica)
REF_INICIO = 1991
REF_FIM = 2020

# Escalas do SPI em meses (3 e 6 = seca agrícola; 12 = seca hidrológica)
ESCALAS_SPI = [3, 6, 12]

# Limiar de seca pelo SPI (-1 = seca moderada ou pior)
LIMIAR_SECA = -1.0
# Um ano conta como "ano de seca" se tiver pelo menos este nº de meses com SPI-6 <= LIMIAR_SECA
MESES_MIN_SECA = 3

# Google Earth Engine: o ID do projeto fica em src/config_local.py (fora do git)
# ou na variável de ambiente GEE_PROJECT
try:
    from config_local import GEE_PROJECT
except ImportError:
    GEE_PROJECT = os.environ.get("GEE_PROJECT", "SEU-PROJETO-GEE")

UF = "BA"
COD_UF = 29

for pasta in (RAW_DECRETOS, RAW_GARANTIA_SAFRA, RAW_SEMIARIDO, PROCESSADOS):
    pasta.mkdir(parents=True, exist_ok=True)
