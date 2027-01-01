# Histórico de versões

Segue o [versionamento semântico](https://semver.org/lang/pt-BR/).

## 1.1.0, 01/01/2027

### Adicionado

- Conferência passagem por passagem com um gabarito, pela opção `--gabarito`, com
  cruzamentos encontrados, contagens corretas e o instante de cada erro.
- Fita de chegada, pela opção `--fita`: uma imagem com uma coluna por quadro, para anotar
  o gabarito sem rever o vídeo inteiro.
- Estudo de resistência em [`RESISTENCIA.md`](RESISTENCIA.md): vinte pontos de 30 cenas que não
  participaram do ajuste, em quatro condições.
- Cena de mão dupla no gerador, com o quadro exato de cada cruzamento.
- Conferência de estilo, tipos, segredos e falhas de código a cada envio.

### Corrigido

- Veículos que se cruzam em sentidos opostos não trocam mais de identidade.
- Saída que não aceita troca de codificação não derruba mais a linha de comando.

### Removido

- O modelo `yolo11n.pt`. Ele é AGPL-3.0, e este repositório é MIT. O pacote `ultralytics`
  baixa o modelo na primeira vez.

O executável publicado na versão 1.0 ainda não tem estas mudanças.

## 1.0.0, 14/08/2026

Primeira versão: contagem em vídeo, câmera e demonstração, com sentido, porte, velocidade
estimada, relatórios e executável para Windows.
