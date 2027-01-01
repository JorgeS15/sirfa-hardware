# SIRFA: hardware do leitor

[English version](README.md)

O **SIRFA** (*Sistema de Interrogação por Radiofrequência para Autenticação*) é um leitor portátil que autentica produtos pela sua resposta espectral. Emite um tom de cada vez entre **4 e 8 GHz** por uma antena e mede a potência recebida numa segunda antena.

Este repositório contém os esquemas e as PCB do leitor, desenhados em KiCad.

**[Ver as placas em 3D](https://jorges15.github.io/sirfa-hardware/)**: placa RF na sua base de alumínio, placa-mãe, ecrã e tampa impressa, em conjunto ou uma de cada vez.

## Sobre o projeto

O SIRFA é um projeto académico, desenvolvido na unidade curricular de Projeto da Licenciatura em Engenharia Eletrotécnica e de Computadores da Escola de Tecnologia e Gestão (ESTG) da Universidade de Leiria e Oeste (ULO), no ano letivo de 2026/2027.

Está dividido em quatro repositórios:

| Repositório | Conteúdo | Online |
|---|---|---|
| **sirfa-hardware** | Esquemas e placas de circuito impresso, em KiCad | [Vista 3D das placas](https://jorges15.github.io/sirfa-hardware/) |
| [sirfa-firmware](https://github.com/JorgeS15/sirfa-firmware) | Programa do microcontrolador e leitor simulado | [Simulador do leitor](https://jorges15.github.io/sirfa-firmware/) |
| [sirfa-software](https://github.com/JorgeS15/sirfa-software) | Programa para Windows que controla o leitor e exporta as medições |  |
| [sirfa-rf-budget](https://github.com/JorgeS15/sirfa-rf-budget) | Ferramenta de análise usada para dimensionar as cadeias TX e RX | [Balanço RF](https://jorges15.github.io/sirfa-rf-budget/) |

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `SIRFA_RF/` | Placa RF: sintetizador, cadeia TX, cadeia RX e conectores para a placa-mãe |
| `SIRFA_MB/` | Placa-mãe: alimentação, reguladores de baixo ruído, controlo (MCU), periféricos e conectores para a placa RF |
| `libs/` | Bibliotecas partilhadas pelas duas placas: símbolos (`SIRFA.kicad_sym`) e footprints (`SIRFA.pretty/`), e os da placa-mãe (`SIRFA_MB.kicad_sym` e `SIRFA_MB.pretty/`) |
| `mechanical/` | Peças mecânicas: base de alumínio da placa RF e tampa impressa do leitor, geradas a partir dos ficheiros das PCB |
| `docs/` | Visualizador 3D das placas, publicado no GitHub Pages |
| `tools/viewer3d/` | Scripts que geram o modelo do visualizador 3D |
| `tools/checks/` | Resumo das verificações do KiCad (ERC e DRC), que correm no GitHub quando uma placa muda |

As duas placas ligam-se por nove conectores de 2,54 mm: J8, J9, J10, J13, J14, J15 e J18 levam alimentações e sinais, a J17 leva o 3V3_CTRL dos atenuadores RX e GND, e a J16 (2x2) é um apoio a GND. Os LDO e os conversores comutados ficam na placa-mãe, com os LDO numa zona de baixo ruído separada.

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
  - `RF_50`: linhas de 50 Ω em microstrip, largura nominal 1,12 mm (1,17 mm no par de 32 GHz, com uma entrada coplanar com massa de 0,58 mm em J11 e J12). Junto aos pads dos integrados a pista estreita.
  - `RF_DIFF`: pares diferenciais de 100 Ω do sintetizador.

## PCB da placa-mãe

- 108 x 108 mm, mais 4 mm do que a placa RF de cada lado, 6 camadas: F.Cu componentes e sinais, In1 GND, In2 sinais, In3 alimentações, In4 sinais, B.Cu GND (virada para a placa RF).
- Fichas fêmea J8, J9, J10 e J13 a J18 na face de baixo (J10 e J14 são SMD), nas mesmas posições dos headers da placa RF. Ficha do ecrã J4 na face de cima; o ecrã prende em H5 a H8.
- A placa é a tampa da caixa de alumínio: uma faixa de 3,5 mm de cobre GND sem máscara, ao longo do bordo da face de baixo, assenta nas paredes e é presa por 19 parafusos M2.
- Os valores do dielétrico do stack-up ainda são os do KiCad por defeito, a substituir pelos do fabricante.

## Estado atual

Estado em dezembro de 2026:

- Placa RF: rev. 0.39 (esquema e PCB), com os sinais encaminhados na camada de cima, exceto as ligações de alimentação à volta do sintetizador e as ligações do 5V_DET ao C48 e ao C41. Cada zona recebe as alimentações e o controlo pelo seu próprio conector, por isso 3V3_CTRL, 3V3_SYN, 5V_DET, -2V5, 6V_AMP e FILT_SEL só se juntam na placa-mãe, e as 17 ligações em falta desta placa sozinha estão registadas como exclusões do DRC. O filtro de malha tem uma [blindagem](SIRFA_RF/Shielding.md); as outras ainda não estão na placa.
- Em avaliação na placa RF: o divisor da cadeia RX (PDR06390 no esquema atual) e os conectores de aperto (2,92 mm no J11 e no J12, SMA nos restantes, com o mesmo footprint), cujas medidas falta confirmar numa amostra.
- Placa-mãe: esquema e primeiro layout, rev. 0.16. Alimentação por jack DC ou USB-C, para já sem bateria. Há peças por confirmar.
- Nenhuma das placas foi ainda fabricada.

## Autor

Jorge Santos, ESTG, Universidade de Leiria e Oeste.

Orientador: Professor Doutor Luís Miguel Moreira Mendes.
