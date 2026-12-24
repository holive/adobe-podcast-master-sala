# Adobe Podcast · Master com Sala Plus

Masterização de voz para palestras e podcasts. O ponto de partida é o WAV exportado pelo Adobe Podcast Enhance Speech. A versão Sala Plus aumenta a ambiência em 1,5 dB e mantém o decaimento, a equalização e a compressão da edição 2.

## Fluxo de trabalho

1. Passe a gravação pelo Adobe Podcast e exporte o WAV.
2. Informe o caminho do WAV ao Codex e peça “aplique a master com sala” ou rode o comando abaixo na pasta do projeto.
3. Ouça o resultado em um trecho com fala forte e outro com pausas. O arquivo original fica intacto.

```sh
./master.py "$HOME/Downloads/episodio-enhanced-v2.wav"
```

A saída padrão é `episodio-enhanced-v2-Podcast-Sala.wav`, ao lado da entrada. Para escolher outra pasta ou nome, use `-o`.

```sh
./master.py "$HOME/Downloads/episodio-enhanced-v2.wav" -o "$HOME/Downloads/episodio-final.wav"
```

O comando recusa saídas existentes. Trabalha localmente e exibe duração, volume integrado e pico verdadeiro ao final. O repositório guarda só o código, a documentação e os testes. Mantenha os áudios fora do Git.

## Ambiente

macOS com Accelerate, Clang (Command Line Tools), Python 3.9+ e FFmpeg com os filtros ebur128 e alimiter. O processo compila os dois módulos em uma pasta temporária no destino. Reserve cerca de 3 GB livres por hora de gravação. Para arquivos longos, o processamento mantém o estado entre as janelas e usa arquivos mapeados em memória.

## Edição 2 com sala

- WAV mono, 48 kHz, PCM de 24 bits. A duração da entrada é preservada.
- A curva de voz atenua o subgrave abaixo de 75 Hz, reforça o corpo em 145 e 183 Hz e reduz a ressonância em 456 Hz. O controle dinâmico ajusta graves, médios e sibilância a cada janela.
- O ganho varia conforme a entrada para buscar −19 LUFS. O reforço máximo é de 18 dB. Um limitador controla picos antes da sala.
- A ambiência usa 12 reflexões iniciais, oito linhas de atraso, decaimento nominal de 365 ms e nível RMS de −19,0 dB em relação à voz. O efeito termina junto com a gravação.
- A saída passa por medição de pico verdadeiro. Se passar de −1 dBTP, uma segunda renderização limita os picos. O volume final pode variar.

A curva foi ajustada para a voz da amostra aprovada. Para uma nova captação, vale validar um minuto antes de processar o episódio. Use o arquivo que saiu do Adobe uma única vez. Reaplicar a master acumula equalização e reverberação.

## Verificação local

O teste requer o WAV do Adobe de 60 segundos e a referência de um minuto da Sala Plus. Ele compara as amostras com tolerância para arredondamento, testa a proteção contra sobrescrita e verifica a duração ao repetir a entrada por dois minutos.

```sh
python3 test.py /caminho/Original-120-180-enhanced-v2.wav /caminho/Podcast-Edicao-2-Sala-Plus.wav
```

A referência de 60 segundos mediu −19,0 LUFS e −2,0 dBTP.
