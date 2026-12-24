# Combinado C · Master local de voz

Use a gravação bruta. Um comando aplica **ClearVoice → restauração personalizada → Sala Plus → Timbre C**. Não é necessário enviar o áudio a um serviço externo. A internet só é necessária na [instalação inicial](RESTAURACAO.md).

## Neste Mac

Na pasta do projeto, execute

```sh
source ../Podcast/Lab/.venv/bin/activate
./master.py "$HOME/Downloads/episodio.wav" -o "$HOME/Downloads/episodio-final.wav"
```

Sem `-o`, o arquivo recebe o sufixo `-combinado-Sala-Plus-Timbre-C.wav`. O comando preserva a entrada e recusa saídas existentes. Use WAV ou MP3 bruto. Para uma voz já encorpada, experimente `--strength 0.5` em um trecho representativo. Não aplique a cadeia novamente a uma master pronta.

## Sala Plus

- WAV mono, 48 kHz, PCM de 24 bits. A duração da entrada é preservada.
- A curva de voz atenua o subgrave abaixo de 75 Hz, reforça o corpo em 145 e 183 Hz e reduz a ressonância em 456 Hz. O controle dinâmico ajusta graves, médios e sibilância a cada janela.
- O ganho varia conforme a entrada para buscar −19 LUFS. O reforço máximo é de 18 dB. Um limitador controla picos antes da sala.
- A ambiência usa 12 reflexões iniciais, oito linhas de atraso, decaimento nominal de 365 ms e nível RMS de −19,0 dB em relação à voz. O efeito termina junto com a gravação.
- A saída passa por medição de pico verdadeiro. Se passar de −1 dBTP, uma segunda renderização limita os picos. O volume final pode variar.

## Timbre C para o Combinado

A preferência de escuta foi por uma voz com mais corpo, médios menos insistentes e agudos suaves. Preserve a articulação, os finais de palavra e a sensação de sala curta. Na comparação com o Adobe, o Combinado tinha cerca de 3,2 dB a menos entre 100 e 150 Hz e 1,3 dB a mais entre 1,5 e 2,2 kHz. Essas diferenças descrevem o minuto testado. Cada captação pede uma nova escuta.

O comando padrão já inclui o Timbre C. Para comparar intensidades a partir de uma versão intermediária que recebeu apenas a Sala Plus após a restauração, use o acabamento isolado.

```sh
python timbre.py combinado-sala-plus.wav -o combinado-C.wav
python timbre.py combinado-sala-plus.wav --strength 0.5 -o combinado-C-leve.wav
```

- A intensidade 1 reproduz C. A curva completa em `timbre.py` tem pontos de +6 dB em 94 Hz, +3,2 dB em 125 Hz, −1,35 dB em 1,65 kHz e −0,45 dB em 6 kHz. A intensidade 0,5 reduz cada ajuste em dB pela metade. O filtro FIR de fase linear compensa o atraso e preserva a duração.
- Para outra voz, selecione um minuto com fala forte e fraca, pausas e consoantes. Reavalie o perfil de restauração para essa captação. Compare a Sala Plus sem ajuste, C leve e C na mesma sonoridade integrada. Se os graves já forem fortes ou houver sopros no microfone, comece pela versão leve. Recue se as vogais ficarem abafadas ou se as palavras perderem clareza.
- A meta é −19 LUFS, com prioridade para o teto de −1 dBTP. A sala permanece em 365 ms e −19 dB relativos. Se o fim de uma palavra sumir, examine a restauração antes da master. A equalização não recupera trechos removidos.

Para conferir o resultado com os WAVs locais A e C do teste de timbre, rode `python test_timbre.py /caminho/A.wav /caminho/C.wav`. A referência C tem 60 s, −19,0 LUFS e −2,3 dBTP.
