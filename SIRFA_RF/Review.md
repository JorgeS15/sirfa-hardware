# SIRFA RF | Ensaio de blindagem

Comparação com RF_layout_suave. Placa única 100 × 100 mm, componentes RF na frente, bordo inferior livre. Esta é uma variante de estudo. Não enviar para fabrico.

## Implantação

- XTAL1 rodou 90° e subiu 3,11 mm. C106 acompanha a alimentação. A pista da referência aumentou de 9,65 para 13,66 mm.
- R11–R14 e C32–C34 subiram 2,20 mm e deslocaram-se 1,70 mm para a esquerda. CPOUT passou de 4,41 para 3,92 mm e VTUNE de 8,73 para 10,34 mm. A guarda inferior de massa subiu de y=85,85 para y=83,90 mm.
- A linha tracejada em User.1 assinala uma reserva parcial para a blindagem. Está aberta junto das passagens de sinal. Ainda faltam a seleção da caixa, altura, recortes e a faixa de cobre de soldadura. Confirmar também as ligações à motherboard.
- U24 e o respetivo circuito de entrada rodaram 45° no sentido horário. A distância mínima aproximada entre os eixos de RF_TX_CPL_DET e RF_TX_BYPASS passou de 2,87 para 4,43 mm. A soma de pistas de RF_TX_CPL_DET incluindo a derivação passou de 12,66 para 14,89 mm. O isolamento real ainda requer medição.
- Mantiveram-se os centros dos pares a 12 mm. A largura de 11,16 mm do contorno de montagem deixa 0,84 mm entre contornos. Confirmar acesso da ferramenta e montagem no laminado com os conectores finais. O Amphenol 132289 está limitado a 18 GHz. Selecionar lançamentos adequados a 32 GHz e rever as transições J11/J12.

## Portas e máscara

C122 em J3 e C123 em J5 são propostas de 100 pF em 0402. Confirmar valores, potência, banda e parâmetros S antes da compra. D11, D12, D16, D17, D21, D22 e D15 ligam respetivamente J1, J2, J6, J7, J11, J12 e J5 à massa pelo lado do conector. Usou-se provisoriamente o PGB1010402 de D3/D4. O símbolo gráfico de base continua a ser o genérico usado no projeto para D3, com os dados do componente corrigidos. Validar o desempenho RF e ESD com as transições e os conectores reais.

As pistas RF, arcos e transições poligonais têm abertura de F.Mask de 0,03 mm por lado. Marcas de serigrafia sobrepostas passaram para F.Fab. Conferir os limites de máscara com o fabricante e usar a camada de montagem para orientação.

## Verificação

RO4350B de 0,51 mm, Dk 3,48, Df 0,0037, cobre 35 µm. Microstrip isolada sem máscara, estimativa Hammerstad-Jensen com dispersão de Kirschning-Jansen. O cálculo de fase usa a geometria das pistas. O modelo não contempla o acoplamento real nas curvas, componentes, conectores, proteção ou blindagem.

| Par | GHz | Comprimento P / N em mm | Desvio absoluto estimado | Z0 isolada no troço largo |
| --- | ---: | --- | ---: | ---: |
| J7/J6 | 8 | 77,71116 / 77,71117 | 0,44° | 50,01 Ω |
| J1/J2 | 16 | 17,85222 / 17,85222 | 0,00° | 50,44 Ω |
| J12/J11 | 32 | 36,37337 / 36,37333 | 0,30° | 51,17 Ω |

A secção uniforme de 0,87 mm com intervalo de 0,60 mm e massa lateral a 0,80 mm deu 99,91 Ω diferenciais no modelo eletrostático 2D RF8_odd.solve com n=2 e box=10. Não se trata de uma simulação openEMS. Os modelos anteriores não correspondem a esta revisão.

O DRC indica 220 avisos de biblioteca e 362 ligações em aberto. Há continuidade nas 64 redes encaminhadas. Os pads numerados correspondem à lista de redes do esquema. B.Cu tem um plano GND único, todas as 1494 vias são GND e não há ilhas de massa sem via em F.Cu. O ERC indica 398 avisos e um erro de pino desligado na folha Reguladores, também presente na revisão de referência. Alimentação e controlo permanecem incompletos.

[Amphenol 132289](https://www.amphenolrf.com/part/132289) · [Littelfuse PGB1](https://www.littelfuse.com/~/media/electronics/datasheets/pulseguard_esd_suppressors/littelfuse_pulseguard_pgb1_datasheet.pdf.pdf)
