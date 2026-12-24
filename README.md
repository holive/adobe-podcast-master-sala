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

## Timbre C para o Combinado

A preferência de escuta foi por uma voz com mais corpo, médios menos insistentes e agudos suaves. Preserve a articulação, os finais de palavra e a sensação de sala curta. Na comparação com o Adobe, o Combinado tinha cerca de 3,2 dB a menos entre 100 e 150 Hz e 1,3 dB a mais entre 1,5 e 2,2 kHz. Essas diferenças descrevem o minuto testado. Cada captação pede uma nova escuta.

A cadeia aprovada partiu da gravação bruta e passou por ClearVoice → filtro de restauração personalizado → Sala Plus → Timbre C. As etapas de restauração ficam no laboratório local. Este ramo fornece a master e o acabamento. Para reproduzir C, use como entrada do comando abaixo o Combinado já masterizado com Sala Plus, antes do ajuste de timbre. Não repita a sala. Para material do Adobe, mantenha o fluxo original acima.

```sh
# No ambiente Python do laboratório ou em um ambiente virtual separado
python -m pip install numpy scipy soundfile
python timbre.py combinado-sala-plus.wav -o combinado-C.wav
python timbre.py combinado-sala-plus.wav --strength 0.5 -o combinado-C-leve.wav
```

- A intensidade 1 reproduz C. A curva completa em `timbre.py` tem pontos de +6 dB em 94 Hz, +3,2 dB em 125 Hz, −1,35 dB em 1,65 kHz e −0,45 dB em 6 kHz. A intensidade 0,5 reduz cada ajuste em dB pela metade. O filtro FIR de fase linear compensa o atraso e preserva a duração.
- Para outra voz, selecione um minuto com fala forte e fraca, pausas e consoantes. Reavalie o perfil de restauração para essa captação. Compare a Sala Plus sem ajuste, C leve e C na mesma sonoridade integrada. Se os graves já forem fortes ou houver sopros no microfone, comece pela versão leve. Recue se as vogais ficarem abafadas ou se as palavras perderem clareza.
- A meta é −19 LUFS, com prioridade para o teto de −1 dBTP. A sala permanece em 365 ms e −19 dB relativos. Se o fim de uma palavra sumir, examine a restauração antes da master. A equalização não recupera trechos removidos.

Para conferir o resultado com os WAVs locais A e C do teste de timbre, rode `python test_timbre.py /caminho/A.wav /caminho/C.wav`. A referência C tem 60 s, −19,0 LUFS e −2,3 dBTP.
