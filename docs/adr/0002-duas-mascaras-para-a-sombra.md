# 2. Duas máscaras para separar sombra de veículo escuro

Situação: aceita.

## Contexto

O MOG2 marca sombra com um valor próprio. Descartar esse valor separa carros vizinhos,
mas apaga o carro cinza sobre asfalto cinza, que tem a mesma assinatura de uma sombra.

## Decisão

A máscara forte define os objetos. Uma região da máscara completa com quase nenhum pixel
forte dentro também entra, porque sombra de veículo nasce colada no veículo.

## Consequências

- O carro escuro volta a ser contado sem juntar os vizinhos.
- Sombra de algo fora do quadro pode virar veículo. Está nas limitações.
