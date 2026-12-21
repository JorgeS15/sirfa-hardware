# Blindagens da placa SIRFA_RF: revisão

Data: 21 de dezembro de 2026. Refere-se à PCB com o amplificador TX a 45°.
Estado: em aberto. Nada disto está ainda na PCB.

## Proposta do Jorge

1. Uma blindagem sobre o filtro de malha.
2. Duas sobre o amplificador TX (U3), a separar a entrada da saída, para evitar realimentação.
3. Uma grande sobre toda a cadeia TX.
4. Uma grande sobre toda a cadeia RX.

Preferência: comprar blindagens já feitas e soldá-las.

## De onde vêm os números

- **Folgas:** medidas no ficheiro da PCB, sobre os contornos lidos da imagem do Jorge (erro possível de umas décimas de mm).
- **Ressonâncias:** cálculo com a fórmula da cavidade retangular fechada, com ar e sem placa nem componentes. É uma estimativa e não vem dos documentos do projeto.
- **Sugestões:** opinião de projeto, a confirmar.

## O que já funciona

- **Entre TX e RX:** há cerca de 2 mm livres, sem pistas a atravessar. Uma parede em y ≈ 113,5 mm pode servir as duas.
- **Filtro de malha:** cabe como desenhado. CPOUT e VTUNE atravessam a parede do lado do U1 e precisam de abertura. O componente mais próximo por fora é o FB1, a 0,4 mm.

## O que é preciso ajustar

| Zona | Problema | Sugestão |
|---|---|---|
| Divisória do amplificador | Passa por cima do U3 e não pode ser soldada aí | Ver "Blindagens compradas" |
| Caixa do amplificador | A parede toca no L2 e no C46; R21, C47 e L1 ficam a 0,1 a 0,3 mm | Afastar a parede cerca de 1 mm e desviar C44 e C45 |
| Entrada e saída do amplificador | As linhas RF (1,12 mm) atravessam a parede | Aberturas nas paredes |
| Bordo direito | C31 a 0,1 mm da parede | Recuar o C31 |
| Bordos com fichas SMA | A parede coincide com as fichas | Aberturas, ou parede recuada para dentro das fichas |

Os pinos do U3 dos dois lados por onde passa a divisória (4, 5, 6, 10, 11 e 12) são NC, por isso a divisória não corta sinais.

## Riscos

### 1. Ressonância das caixas grandes (o principal)

| Caixa | Dimensões | Primeira ressonância | Modos até 8 GHz |
|---|---|---|---|
| TX | 100 × 63 mm | 2,8 GHz | 11 |
| RX | 100 × 37 mm | 4,3 GHz | 4 |
| Amplificador, sem divisória | 10,3 × 12,3 mm | 19 GHz | 0 |
| Metade do amplificador | 12 × 6 mm | 28 GHz | 0 |

A banda de trabalho das cadeias é de 4 a 8 GHz, por isso as caixas grandes podem ressoar dentro dela. Formas de reduzir o risco:

- dividir em caixas mais pequenas;
- pôr paredes interiores, a começar por uma entre o sintetizador e a cadeia TX;
- pôr material absorvente na tampa.

### 2. Acoplamento dentro da caixa TX

A caixa grande junta o sintetizador, as saídas de 8, 16 e 32 GHz, a cadeia TX e os detetores. Protege do exterior, mas não isola estes blocos uns dos outros.

### 3. Montagem

- As caixas do amplificador e do filtro de malha ficam dentro da caixa TX, por isso têm de ser mais baixas do que ela.
- Uma caixa soldada dificulta o acesso para medir e reparar. Convém uma base soldada com tampa amovível.

## Blindagens compradas

- **Dimensões:** não verifiquei o que existe à venda. Caixas de 100 × 63 mm e 100 × 37 mm podem não existir já feitas. Várias caixas pequenas serão talvez mais fáceis de encontrar e também reduzem as ressonâncias.
- **Amplificador:** com caixas soldadas, a separação entre entrada e saída é o ponto difícil, porque a parede não assenta sobre o chip. Entre o U3 e os condensadores C42 e C35 há só cerca de 0,8 mm de cada lado. As opções são:
  - uma só caixa, com uma divisória presa à tampa e recortada sobre o chip;
  - uma só caixa sem divisória, que isola do resto mas não separa a entrada da saída;
  - afastar C42 e C35 para caberem duas caixas.
- **Alternativa:** uma tampa de alumínio maquinado, aparafusada, com todas as paredes e a divisória numa só peça.

## Quando decidir

**Antes de encaminhar os sinais de controlo e a alimentação:**
- [ ] Escolher entre caixas pequenas e caixas grandes
- [ ] Reservar as faixas de massa para as paredes, sem componentes nem pistas
- [ ] Mover C31, C44 e C45

**Antes de fabricar a placa:**
- [ ] Escolher os modelos e confirmar dimensões, altura e largura da parede
- [ ] Criar os footprints e abrir a máscara de solda nas faixas
- [ ] Confirmar a posição das aberturas nas linhas RF
