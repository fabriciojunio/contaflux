# Tutorial

Como colocar o Contaflux para rodar em qualquer computador e contar veículos
nos vídeos. São dez minutos, a maior parte esperando download.

---

## Caminho rápido: só quero ver funcionando

Baixe o `Contaflux.exe` em
[github.com/fabriciojunio/contaflux/releases](https://github.com/fabriciojunio/contaflux/releases/latest)
e dê dois cliques nele. Ele abre uma janela com uma rodovia simulada, conta os
veículos e no fim diz se a contagem bateu com o número certo. Não precisa
instalar nada.

O Windows costuma mostrar um aviso de "aplicativo não reconhecido", porque o
arquivo não tem assinatura digital paga. Clique em **Mais informações** e depois
em **Executar assim mesmo**.

Para contar seus próprios vídeos pelo executável, crie uma pasta `videos` ao
lado dele, coloque os arquivos dentro e escolha a opção de menu correspondente.

Esse caminho serve para verificar que está tudo bem e para apresentar em
qualquer computador. Para o sistema completo, com reconhecimento de veículo,
siga abaixo.

---

## 1. Instalar

Precisa de **Python 3.10 ou mais novo**. Para conferir se já tem:

```
python --version
```

Se aparecer erro ou uma versão menor que 3.10, instale de
[python.org/downloads](https://www.python.org/downloads/). **No Windows, marque
a caixa "Add Python to PATH"** na primeira tela do instalador. Sem ela, o
comando `python` não é reconhecido depois.

Baixe o projeto:

```
git clone https://github.com/fabriciojunio/contaflux.git
cd contaflux
```

Sem git, dá para usar o botão verde **Code → Download ZIP** no GitHub e
descompactar.

Crie o ambiente e instale:

```
python -m venv .venv
```

Ative. No **Windows**:

```
.venv\Scripts\activate
```

No **Linux ou macOS**:

```
source .venv/bin/activate
```

Você sabe que deu certo quando aparecer `(.venv)` no começo da linha. Agora:

```
pip install -e .
```

---

## 2. Baixar os vídeos

Os vídeos não vêm no repositório porque são centenas de megabytes e deixariam
o download do projeto pesado para sempre. Eles são baixados na hora:

```
python baixar_videos.py
```

São cinco vídeos de rodovia, todos do Pixabay, sob licença que permite uso livre.
Se a internet cair no meio, rode o comando de novo: ele pula os que já vieram e
baixa só o que falta.

Cada um foi conferido olhando a tela, e não só o número: as caixas de detecção
precisam cair em cima dos veículos e em mais nada.

O `01-rodovia-de-frente` é o melhor para demonstrar, porque os carros passam
bem perto da câmera. Já o `04-rua-com-arvores` e o `05-rodovia-urbana` estão na
coleção de propósito: têm prédio, árvore e a cidade inteira ao fundo, e servem
para mostrar que o entorno não vira contagem.

---

## 2.1 Ligar o reconhecimento de veículo

Esta parte é opcional e vale muito a pena. Sem ela, o programa acha os veículos
pelo movimento, o que funciona em pista limpa mas confunde nuvem, sombra e
pedestre com carro. Com ela, ele reconhece o veículo:

```
pip install ultralytics
```

Na primeira execução ele baixa o modelo sozinho, cerca de 6 MB. Depois disso
funciona sem internet. Para conferir qual está em uso, olhe a primeira linha
que o programa imprime:

```
Detectando por reconhecimento de veículo (YOLO).
```

Sem placa de vídeo é mais lento, cerca de seis vezes. Se quiser a versão rápida
sem reconhecimento, use `--detector movimento`.

**Na demonstração o programa avisa que vai contar por movimento, e está certo.**
A cena de demonstração é desenhada, e um reconhecedor treinado em foto de rua
não enxerga retângulo desenhado. A linha que aparece é esta:

```
Cena sintética: contando por movimento, porque o reconhecimento não enxerga
veículo desenhado.
```

Em vídeo de verdade ele volta a usar o reconhecimento sozinho.

**O executável não traz o reconhecimento**, porque ele sozinho somaria quase um
gigabyte. Quem quiser essa parte roda pelo Python.

Você também pode usar **seus próprios vídeos**: é só copiar os arquivos para a
pasta `videos`. Funciona com `.mp4`, `.avi`, `.mkv`, `.mov` e `.webm`.

---

## 3. Rodar

```
python -m contaflux --menu
```

Aparece a lista:

```
Vídeos disponíveis:
--------------------------------------------------------------
   1. 01-rodovia-de-frente.mp4  (1920x1080, 60s)
   2. 02-rodovia-lateral.mp4  (3840x2160, 26s)
   ...
--------------------------------------------------------------
Qual vídeo? (1 a 5, ou q para sair):
```

Digite o número e aperte Enter. **Pronto, não precisa fazer mais nada.**

O programa assiste alguns segundos do vídeo sozinho, vê por onde os carros
passam e para onde vão, e coloca a linha de contagem atravessada no caminho
deles. Aparece na tela algo assim:

```
Observando o tráfego para posicionar a linha...
  104 veículos observados. Linha em 359,770 até 334,-222.
```

O vídeo começa a rodar com:

- uma **caixa verde** em volta de cada veículo acompanhado
- o **rastro** do caminho que ele fez
- a caixa mudando para **vermelho** no instante em que é contado
- o **placar** no canto superior esquerdo

Na janela: **espaço** pausa, **q** encerra.

---

## 4. A linha de contagem

O programa a posiciona sozinho, e o resto desta seção só interessa se você
quiser mudá-la. Ela fica **atravessada no caminho dos carros**, nunca junto com
ele.

| A via aparece assim | A linha fica assim |
|---|---|
| carros vindo de frente, em direção à câmera | horizontal, cruzando a pista |
| carros passando de um lado para o outro | vertical, cruzando a pista |
| via em diagonal | diagonal, perpendicular à pista |

Duas dicas que fazem diferença:

- **Coloque a linha onde os carros já estão grandes na imagem.** Lá no fundo do
  quadro eles têm poucos pixels e o sistema pode não enxergá-los.
- **Para contar só uma pista**, marque a linha cobrindo apenas ela. O que passa
  fora do trecho marcado não entra na conta. É assim que se ignora o sentido
  contrário.

Isso é o que o programa faz sozinho, e na maioria dos vídeos ele acerta. Você só
precisa marcar à mão quando quiser algo específico, como contar apenas uma das
pistas. Nesse caso:

```
python -m contaflux videos/01-rodovia-de-frente.mp4 --desenhar-linha
```

Abre o primeiro quadro e você marca com dois cliques: um de cada lado da via, e
Enter para confirmar. A linha aparece em amarelo acompanhando o mouse, e **R**
refaz se errar.

---

## 5. Guardar o resultado

```
python -m contaflux videos/01-rodovia-de-frente.mp4 --csv resultado.csv
```

O CSV abre no Excel e tem uma linha por veículo: identificador, quadro,
segundo, sentido e porte.

Para gravar o vídeo já anotado, com as caixas e o placar desenhados:

```
python -m contaflux videos/01-rodovia-de-frente.mp4 --gravar contado.mp4
```

Para processar sem abrir janela, útil para rodar vários de uma vez:

```
python -m contaflux videos/01-rodovia-de-frente.mp4 --sem-janela --csv resultado.csv
```

### Conferir se a contagem está certa

O total certo pode esconder erros que se cancelam. Para conferir de verdade:

1. Gere a fita de chegada. Cada coluna é um quadro do vídeo, só no lugar da linha, e
   cada veículo que passa aparece como uma mancha:

   ```
   python -m contaflux via.mp4 --fita fita.png
   ```

2. Assista ao vídeo e anote cada passagem em um CSV com duas colunas. Use os mesmos
   nomes de sentido que o programa mostra no resumo:

   ```
   segundo,sentido
   3.2,sentido A
   5.9,sentido B
   ```

3. Rode com o gabarito. O programa diz quantos encontrou, quantos perdeu, quantos
   inventou e em que instante:

   ```
   python -m contaflux via.mp4 --gabarito anotado.csv
   ```

Anote antes de olhar o resultado do programa. Quem já viu o número tende a concordar
com ele.

---

## 6. Câmera ao vivo

```
python -m contaflux 0
```

O `0` é a câmera padrão. Se tiver mais de uma, tente `1`, `2` e assim por
diante.

**Deixe a cena vazia nos primeiros cinco segundos.** O sistema usa esse tempo
para aprender como é o fundo sem nenhum veículo. O que estiver parado ali nesse
momento passa a ser considerado cenário e não será contado depois.

---

## 7. Velocidade

Para o programa dizer a velocidade em km/h, ele precisa saber quantos metros de
via cabem na largura da imagem. Meça ou estime, e informe:

```
python -m contaflux videos/01-rodovia-de-frente.mp4 --metros 30
```

Sem essa informação não há como converter pixel em metro, e o programa deixa a
velocidade em branco em vez de inventar um número.

---

## Problemas comuns

**"python não é reconhecido"** — o Python não foi adicionado ao PATH. Reinstale
marcando a caixa "Add Python to PATH", ou use `py` no lugar de `python`.

**A janela abre preta ou não abre** — acontece em máquina sem interface gráfica
(servidor, WSL sem X). Use `--sem-janela --csv resultado.csv`.

**A contagem parece alta demais** — quase sempre é a linha atravessando algo que
se mexe e não é veículo: pedestre na calçada, galho de árvore, sombra de nuvem.
Use `--desenhar-linha` e marque só o trecho de asfalto.

**A contagem parece baixa demais** — a linha provavelmente caiu numa parte do
quadro onde os carros ainda são pequenos. Use `--desenhar-linha` e marque mais
perto da câmera.

**"Não foi possível usar a câmera"** — outro programa pode estar usando (Teams,
Meet, Zoom). Feche e tente de novo. No Windows, confira também em
Configurações → Privacidade e segurança → Câmera.

**O vídeo está tremido** — o método parte do princípio de que a câmera não se
mexe. Filmagem na mão, dashcam ou drone não funcionam, e não é questão de
ajuste: sem fundo fixo não há como separar o que se move.

---

## Comandos, resumidos

| Comando | O que faz |
|---|---|
| `python -m contaflux --menu` | escolhe o vídeo pela lista e conta sozinho |
| `python -m contaflux arquivo.mp4` | conta um vídeo, deduzindo a linha sozinho |
| `python -m contaflux 0` | conta pela câmera ao vivo |
| `python -m contaflux` | roda a demonstração, sem precisar de vídeo |
| `--desenhar-linha` | marca a linha com o mouse |
| `--linha x1,y1,x2,y2` | informa a linha em números |
| `--csv arquivo.csv` | grava a planilha de passagens |
| `--gravar saida.mp4` | grava o vídeo anotado |
| `--metros 30` | liga a estimativa de velocidade |
| `--sem-janela` | processa sem abrir janela |
| `--mascara` | mostra ao lado o que o sistema enxerga como movimento |
| `--detector yolo` | força o reconhecimento de veículo |
| `--detector movimento` | força a subtração de fundo, que é mais rápida |

Para ver tudo:

```
python -m contaflux --ajuda
```
