# SIRFA: hardware do leitor

[English version](README.md)

**SIRFA** (*Sistema de Interrogação por Radiofrequência para Autenticação*) é um leitor portátil de autenticação.

O leitor emite um tom de cada vez entre **4 e 8 GHz** pela antena TX e mede a potência recebida na antena RX com um detetor de potência. Este repositório contém os esquemas e a PCB do leitor, desenhados em KiCad.

**[Ver as placas em 3D](https://jorges15.github.io/sirfa-hardware/)**: placa RF, placa-mãe e display, em conjunto ou uma de cada vez.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `SIRFA_RF/` | Placa RF: sintetizador, cadeia TX, cadeia RX e conectores para a placa-mãe |
| `SIRFA_MB/` | Placa-mãe: alimentação, reguladores de baixo ruído, controlo (MCU), periféricos e conectores para a placa RF (em desenvolvimento) |
| `libs/` | Bibliotecas partilhadas pelas duas placas: símbolos (`SIRFA.kicad_sym`) e footprints (`SIRFA.pretty/`), e os da placa-mãe (`SIRFA_MB.kicad_sym` e `SIRFA_MB.pretty/`) |
| `docs/` | Visualizador 3D das placas, publicado no GitHub Pages |
| `tools/viewer3d/` | Scripts que geram o modelo do visualizador 3D |

As duas placas ligam-se por nove conectores de 2,54 mm: J8, J9, J10, J13, J14, J15 e J18 levam alimentações e sinais, J16 e J17 são apoios a GND. Os LDO e os conversores comutados ficam na placa-mãe, com os LDO numa zona de baixo ruído separada.

### Placa RF (`SIRFA_RF`)

**Geração de sinal:** oscilador de referência Crystek CCHD-575 (100 MHz) e sintetizador Analog Devices ADF4371 (VCO de 4 a 8 GHz, com saídas até 32 GHz), com balun Mini-Circuits NCR2-113+ na saída auxiliar. As saídas RF8, RF16 e RF32 têm conectores próprios.

**Cadeia TX:** atenuador HMC425A → amplificador PMA3-14LN+ → filtro passa-baixo LFCW-8000+ (8 GHz) → filtro passa-baixo LFCN-6000D+ (6 GHz) ou bypass, escolhido por dois switches ADRF5019 → acoplador direcional FPC06076 → proteção ESD → antena TX. As portas acoplada e isolada do acoplador têm cada uma um detetor AD8318.

**Cadeia RX:** antena RX → proteção ESD → amplificador PMA3-14LN+ → divisor (uma saída para o conector RX_OUT) → dois atenuadores HMC425A → filtro de 8 GHz → filtro de 6 GHz ou bypass → detetor AD8318.

**Alimentações (na placa-mãe):** reguladores LT3041 (3,3 V do sintetizador) e LT3045 (3,3 V de controlo, 5 V e 6 V), LT3093 para a tensão negativa dos switches e LTC1983 (charge pump).

## Requisitos

- **KiCad 10** (formato de ficheiro 20260306). Versões anteriores não abrem estes ficheiros.
- As bibliotecas são carregadas a partir de `libs/` através das tabelas `sym-lib-table` e `fp-lib-table` de cada projeto, por isso não é preciso instalar nada à parte.

## PCB da placa RF

- Substrato **Rogers RO4350B**: εr = 3,48, tan δ = 0,0037, dielétrico de 0,51 mm, cobre de 35 µm (valores do stack-up do projeto).
- Net classes no projeto:
  - `RF_50`: linhas de 50 Ω em microstrip, largura nominal 1,12 mm (1,17 mm nas saídas de 32 GHz). Junto aos pads dos integrados a pista estreita.
  - `RF_DIFF`: pares diferenciais de 100 Ω do sintetizador.

## PCB da placa-mãe

- 100 x 100 mm, com o contorno da placa RF, 6 camadas: F.Cu componentes e sinais, In1 GND, In2 sinais, In3 alimentações, In4 sinais, B.Cu GND (virada para a placa RF).
- Fichas fêmea J8, J9, J10 e J13 a J18 na face de baixo (J10 e J14 são SMD), nas mesmas posições dos headers da placa RF. Ficha do ecrã J4 na face de cima; o ecrã prende em H6 e H8 e o lado esquerdo precisa de apoio na caixa.
- Os valores do dielétrico do stack-up ainda são os do KiCad por defeito, a substituir pelos do fabricante.

## Estado atual (dezembro de 2026)

- Esquema da placa RF (rev. 0.9) com as correções da revisão de 10/12/2026 e etiquetas nas linhas RF.
- Pendente no esquema: divisor resistivo em vez do PDR06390, escolha dos conectores SMA.
- PCB da placa RF em curso.
- Esquema da placa-mãe: versão completa (rev. 0.7). Alimentação por jack DC ou USB-C, para já sem bateria.

## Autor

Jorge Santos, Licenciatura em Engenharia Eletrotécnica e de Computadores, Escola Superior de Tecnologia e Gestão, Universidade de Leiria e Oeste. UC de Projeto, 2026/2027.

