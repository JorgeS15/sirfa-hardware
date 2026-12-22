# SIRFA: hardware do leitor

**SIRFA** (*Sistema de Interrogação por Radiofrequência para Autenticação*) é um leitor portátil de autenticação.

O leitor emite um tom de cada vez entre **4 e 8 GHz** pela antena TX e mede a potência recebida na antena RX com um detetor de potência. Este repositório contém os esquemas e a PCB do leitor, desenhados em KiCad.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `SIRFA_RF/` | Placa RF: sintetizador, cadeia TX, cadeia RX e conectores para a placa-mãe |
| `SIRFA_MB/` | Placa-mãe: alimentação, reguladores de baixo ruído, controlo (MCU), periféricos e conectores para a placa RF (em desenvolvimento) |
| `libs/` | Bibliotecas partilhadas pelas duas placas: símbolos (`SIRFA.kicad_sym`) e footprints (`SIRFA.pretty/`), e os da placa-mãe (`SIRFA_MB.kicad_sym` e `SIRFA_MB.pretty/`) |

As duas placas ligam-se por seis conectores de 2,54 mm (J8, J9, J10, J13, J14 e J15), um por zona da placa RF. Os LDO e os conversores comutados ficam na placa-mãe, com os LDO numa zona de baixo ruído separada.

### Placa RF (`SIRFA_RF`)

**Geração de sinal:** oscilador de referência Crystek CCHD-575 (100 MHz) e sintetizador Analog Devices ADF4372 (VCO de 4 a 8 GHz), com balun Mini-Circuits NCR2-113+ na saída auxiliar. A placa vai passar para o ADF4371, que é compatível pino a pino.

**Cadeia TX:** atenuador HMC425A → amplificador PMA3-14LN+ → filtro passa-baixo LFCW-8000+ (8 GHz) → filtro passa-baixo LFCN-6000D+ (6 GHz) ou bypass, escolhido por dois switches ADRF5019 → acoplador direcional FPC06076 → proteção ESD → antena TX. As portas acoplada e isolada do acoplador têm cada uma um detetor AD8318.

**Cadeia RX:** antena RX → proteção ESD → amplificador PMA3-14LN+ → divisor (uma saída para o conector RX_OUT) → dois atenuadores HMC425A → filtro de 8 GHz → filtro de 6 GHz ou bypass → detetor AD8318.

**Alimentações (na placa-mãe):** reguladores LT3045 (3,3 V, 5 V e 6 V), LT3093 para a tensão negativa dos switches e LTC1983 (charge pump).

## Requisitos

- **KiCad 10** (formato de ficheiro 20260306). Versões anteriores não abrem estes ficheiros.
- As bibliotecas são carregadas a partir de `libs/` através das tabelas `sym-lib-table` e `fp-lib-table` de cada projeto, por isso não é preciso instalar nada à parte.

## PCB da placa RF

- Substrato **ZYF300CA-C** (PTFE): εr = 2,94 a 10 GHz, tan δ ≈ 0,0016, dielétrico de 0,76 mm.
- Net classes no projeto:
  - `RF_50`: linhas de 50 Ω em microstrip, largura 1,9 mm.
  - `RF_DIFF`: pares diferenciais de 100 Ω do sintetizador.

## Estado atual (v0.8, dezembro de 2026)

- Esquema da placa RF com as correções da revisão de 10/12/2026 e etiquetas nas linhas RF.
- Pendente no esquema: troca para o ADF4371, divisor resistivo em vez do PDR06390, escolha dos conectores SMA e footprints dos mezaninos.
- PCB da placa RF por começar.
- Esquema da placa-mãe: versão completa (rev. 0.5), por rever. Alimentação por jack DC ou USB-C, para já sem bateria.

## Autor

Jorge Santos, Licenciatura em Engenharia Eletrotécnica e de Computadores, Escola Superior de Tecnologia e Gestão, Universidade de Leiria e Oeste. UC de Projeto, 2026/2027.

