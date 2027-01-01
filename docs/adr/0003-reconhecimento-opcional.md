# 3. Reconhecimento por rede neural é opcional e fica fora do repositório

Situação: aceita. Revista em 01/01/2027.

## Contexto

O reconhecimento evita contar guindaste, nuvem e reflexo, mas soma centenas de megabytes
e é lento sem placa de vídeo. O pacote `ultralytics` e os modelos YOLO são AGPL-3.0, e
este projeto é MIT. Um arquivo de modelo chegou a ser versionado aqui.

## Decisão

Quem quer o modo instala o pacote, que baixa o modelo. Nenhum arquivo `.pt` entra no
repositório. Sem o pacote, o programa avisa e usa a subtração de fundo.

## Consequências

- A instalação padrão depende só de NumPy e OpenCV.
- Quem distribuir um produto com o reconhecimento precisa cumprir a AGPL.
- O arquivo antigo continua no histórico do Git, que não foi reescrito.
