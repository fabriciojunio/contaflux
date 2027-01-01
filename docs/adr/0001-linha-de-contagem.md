# 1. Contar o cruzamento de uma linha, e não a presença na tela

Situação: aceita.

## Contexto

O número de objetos na imagem sobe e desce enquanto os veículos entram e saem do quadro.
Um carro parado seria contado para sempre.

## Decisão

O veículo é contado quando o centro dele troca de lado em relação a um segmento. A troca
aparece na mudança de sinal do produto vetorial entre dois quadros.

## Consequências

- Cada identidade conta uma vez, e o lado de origem dá o sentido.
- A contagem passa a depender do rastreio: se a identidade se perde na linha, o veículo
  se perde ou conta de novo.
- É preciso escolher onde pôr a linha. O programa sugere uma, e a pessoa pode desenhar.
