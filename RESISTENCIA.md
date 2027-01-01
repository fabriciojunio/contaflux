# Até onde a contagem aguenta

Os parâmetros do detector foram ajustados nas cenas da suíte. Acertar nelas, portanto,
diz pouco. Este estudo usa outras cenas, com sementes que não participaram do ajuste, e
piora uma condição de cada vez até o método falhar. O resultado é uma fronteira de uso.

![Quatro gráficos: ruído, luz e espaço entre veículos](estudos/resistencia.svg)

## O que saiu

| Condição | Aguenta até | Onde começa a falhar |
|---|---|---|
| Ruído do sensor | desvio de 12 tons | com 16, encontra 239 de 240 veículos, mas inventa 77; com 20, para de contar |
| Oscilação da luz | 30% do brilho, o máximo testado | não falhou na faixa medida |
| Intervalo, mão única | 12 quadros entre veículos | com 8, encontra 93%; com 6, 81% |
| Intervalo, mão dupla | 28 quadros entre veículos no mesmo sentido | com 20, encontra 94%; com 14, 85% |

Há dois jeitos de errar, e eles pedem cuidados diferentes:

- **Trânsito apertado faz perder veículo, e quase nunca inventar.** Dois carros encostados
  viram uma mancha só. Com 6 quadros de intervalo, as 194 contagens feitas estavam certas
  e 46 veículos ficaram de fora. O total erra para menos.
- **Ruído alto faz inventar.** Com 16 tons, a cada quatro contagens uma não existiu, e só
  1 das 30 cenas saiu exata. O total erra para mais, e por isso conferir só se "está
  contando" não revela o problema.

Com 30 quadros por segundo, 12 quadros são 0,4 segundo entre um veículo e o próximo.

## Como foi medido

Cada ponto junta 30 cenas de 8 veículos, 240 ao todo. Uma contagem só vale como certa
quando existe um cruzamento real no mesmo sentido, a até 0,4 segundo dela, e cada
cruzamento só pode ser usado uma vez. O total sozinho esconderia erros que se cancelam.

- **Cruzamentos encontrados**: dos que aconteceram, quantos foram contados.
- **Contagens corretas**: das contagens feitas, quantas aconteceram.

O intervalo de 95% sorteia cenas inteiras, e não veículos, porque veículos da mesma cena
dividem a luz, o ruído e o trânsito. Quando não houve erro nenhum, o sorteio devolve o
intervalo de 100% a 100%, que é otimista: zero erro em 240 ainda é compatível com uma
taxa de erro perto de 1,2%.

Os números completos estão em [`estudos/resistencia.json`](estudos/resistencia.json). O
gráfico sai desse arquivo, e um teste falha se os dois deixarem de combinar.

```
python estudos/resistencia.py   # refaz a medição (16 minutos no CI)
python estudos/grafico.py       # refaz o desenho
```

## O que isto não prova

As cenas são simuladas. Elas têm textura, sombra, ruído e veículos de tamanhos diferentes,
mas não têm chuva, farol à noite, reflexo no piso nem moto entre dois carros. O estudo
também mede só a subtração de fundo, e não o modo de reconhecimento.

Serve para saber onde o método quebra e para perceber quando uma mudança o piora. Para
afirmar acerto em uma rua de verdade, é preciso anotar um vídeo dela e seguir o
[protocolo de validação](VALIDACAO.md).
