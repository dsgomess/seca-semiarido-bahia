# Seca no semiárido baiano: o decreto chega onde a seca chega?

Quando um município do semiárido decreta situação de emergência por seca, ele abre caminho
para carros-pipa, renegociação de dívidas rurais e outras ajudas. Este projeto cruza **34 anos
de decretos de estiagem e seca** com **chuva medida por satélite** em todos os municípios da
Bahia para responder: **os decretos acontecem onde e quando a seca realmente acontece?**

![Mapa de calor município × ano](outputs/figuras/08_mapa_calor_municipio_ano.png)

## Principais achados (semiárido baiano, 1992–2025)

- **Cerca de 4 em cada 10 decretos não têm seca medida pela chuva**, mesmo aceitando seca no
  ano anterior (decreto atrasado) ou seca longa de 12 meses. No mesmo ano, só 41% coincidem.
- **O contrário também acontece:** 24% dos anos com seca medida não tiveram decreto nem no
  mesmo ano nem no seguinte.
- **Os municípios que mais decretam** têm decreto em 23 a 26 dos 34 anos, mas seca medida em
  só 7 a 13.
- **O número de pessoas afetadas não acompanha a intensidade da seca:** os municípios declaram
  cerca de metade da população afetada com ou sem seca medida.
- **O filtro federal funciona, mas é frouxo:** em 2012–2025, a União reconheceu 86% dos decretos
  com seca medida e 66% dos sem seca.
- **O decreto sai em média 4 meses depois do início da seca**, e esse tempo não diminuiu desde os anos 2000.

> **Como ler estes resultados:** "decreto sem seca medida" **não prova irregularidade**. No
> semiárido, a falta de água pode continuar mesmo com chuva normal (reservatórios vazios, poços
> salinos), e a chuva por satélite tem margem de erro. Os achados mostram **onde vale investigar**,
> não uma conclusão sobre cada município.

## Gráficos

### O decreto acompanha a seca?
![Seca × decreto por ano](outputs/figuras/01_seca_x_decreto_por_ano.png)
Em 2012, a pior seca do período, a chuva indica seca em 98% dos municípios, mas só 31% decretaram.
Os decretos disparam em 2013 e ficam acima de 60% até 2019, embora a chuva só volte a indicar
seca ampla em 2017.

![Quatro grupos](outputs/figuras/03_quatro_grupos.png)

### Onde a seca acontece e onde ela é decretada
![Mapas](outputs/figuras/02_mapas_seca_e_decreto.png)
O SPI mede a seca em relação ao clima normal de cada lugar, por isso a seca medida aparece
no estado todo. Já os decretos se concentram no semiárido (contorno preto).

### Quem mais decreta
![Ranking](outputs/figuras/05_ranking_decretos.png)

### Reconhecimento federal
![Reconhecimento](outputs/figuras/06_reconhecimento_federal.png)
Antes de 2003, o Atlas não registra se o decreto foi reconhecido, por isso o gráfico começa em 2003.

### Pessoas afetadas × intensidade da seca
![Afetados](outputs/figuras/07_afetados_x_intensidade.png)
Afetados declarados ÷ população do Censo 2022, só para decretos a partir de 2010 (antes disso o campo é vazio).

### Tempo de resposta
![Tempo até o decreto](outputs/figuras/04_tempo_ate_decreto.png)

### Época do ano
![Mês dos decretos](outputs/figuras/09_mes_dos_decretos.png)
Picos em março (fim do período chuvoso que falhou) e setembro (auge da estiagem).

## Metodologia

1. **Chuva:** total mensal por município, de 1991 a 2025, a partir do CHIRPS (satélite com
   ajuste por estações), calculado no Google Earth Engine.
2. **Índice de seca (SPI):** para cada município e mês do calendário, a chuva acumulada em
   3, 6 ou 12 meses recebe uma distribuição gama ajustada em 1991–2020 e é convertida para a
   normal padrão. SPI ≤ -1 = seca moderada; ≤ -1,5 = severa; ≤ -2 = extrema.
3. **Ano de seca:** pelo menos 3 meses no ano com SPI-6 ≤ -1.
4. **Decretos:** registros de estiagem (COBRADE 1.4.1.1.0) e seca (1.4.1.2.0) do Atlas Digital
   de Desastres, 1991–2025.
5. **Comparação:** cada município-ano é classificado em seca com decreto, seca sem decreto,
   decreto sem seca ou nem um nem outro. A análise principal usa só os 287 municípios do semiárido.

## Fontes de dados (todas públicas e gratuitas)

| Dado | Fonte |
|---|---|
| Chuva mensal | [CHIRPS](https://www.chc.ucsb.edu/data/chirps), via [Google Earth Engine](https://earthengine.google.com) |
| Decretos de emergência | [Atlas Digital de Desastres no Brasil](https://atlasdigital.mdr.gov.br) (MIDR) |
| Malha municipal e população | [IBGE](https://www.ibge.gov.br) (malha 2022, Censo 2022 via API SIDRA) |
| Municípios do semiárido | [IBGE/SUDENE](https://www.ibge.gov.br/geociencias/cartas-e-mapas/mapas-regionais/15974-semiarido-brasileiro.html), delimitação 2022 |
| Garantia-Safra | [Portal da Transparência](https://portaldatransparencia.gov.br/download-de-dados/garantia-safra) |

## Estrutura

```
src/
  config.py               parâmetros (período, limiar de seca)
  01_municipios.py        malha da Bahia + semiárido
  02_decretos.py          decretos de estiagem/seca
  03_chuva_chirps.py      chuva mensal por município (Earth Engine)
  04_spi.py               índice de seca SPI 3, 6 e 12 meses
  05_garantia_safra.py    pagamentos do Garantia-Safra
  06_painel.py            painel município × mês + matriz seca × decreto
  07_graficos.py          figuras 01–03
  08_analises_extras.py   figuras 04–09
outputs/figuras/          gráficos
data/                     dados brutos e processados (fora do repositório)
```

## Como reproduzir

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
earthengine authenticate
```

1. Crie `src/config_local.py` com o ID do seu projeto no Earth Engine:
   `GEE_PROJECT = "seu-projeto"` (ou defina a variável de ambiente `GEE_PROJECT`).
2. Baixe o Atlas Digital de Desastres em `data/raw/decretos/` e a lista do semiárido em `data/raw/semiarido/`.
3. Rode os scripts em ordem, a partir da pasta `src`:

```powershell
python 01_municipios.py
python 02_decretos.py
python 03_chuva_chirps.py
python 04_spi.py
python 05_garantia_safra.py
python 06_painel.py
python 07_graficos.py
python 08_analises_extras.py
```

## Limitações

- O CHIRPS é uma estimativa por satélite, menos precisa em municípios pequenos.
- O SPI mede falta de **chuva**; a falta de **água** (reservatórios, poços) pode durar mais.
- O decreto depende também da capacidade administrativa de cada município.
- **2012** tem poucos decretos no Atlas, apesar de ter sido a pior seca. Pode ser falha de registro
  na transição para o sistema S2ID, já que os decretos disparam em fevereiro de 2013.
- **2001** teve decretos em massa sem seca medida pelo SPI-6. Pode ter sido uma seca curta, que o
  critério de 3 meses não captura.
- O número de afetados é autodeclarado pelo município e só existe a partir de 2010.

## Em andamento

- **Garantia-Safra:** os pagamentos estão sendo baixados (hoje 2013 a mai/2018). A próxima etapa
  é analisar se a ajuda chega depois do decreto e se acompanha a intensidade da seca.
- Validar o SPI contra o [Monitor de Secas](https://monitordesecas.ana.gov.br) da ANA.

Os dados brutos do Garantia-Safra trazem nome e NIS dos beneficiários. Eles ficam fora do
repositório, e as análises usam apenas totais por município e mês.
