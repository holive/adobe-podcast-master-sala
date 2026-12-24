# Instalação e processamento local

Use macOS com Accelerate, Clang, FFmpeg, uv e Python 3.11. No primeiro uso em outro Mac, execute na pasta do projeto

```sh
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -r restoration/neural.txt
uv pip install --no-deps clearvoice==0.1.2
python -m restoration.fetch ../Podcast/Lab/models
python -m unittest restoration.test_local
./master.py gravacao.wav -o final.wav
```

O instalador baixa o modelo MossFormer2 SE 48K e confere o SHA-256 antes do uso. Para mudar a pasta de modelos, use o mesmo caminho no instalador e em `master.py --models PASTA`. Após a instalação, a inferência roda localmente na CPU. Reserve cerca de 5 GB livres por hora de gravação. O programa trabalha em blocos de oito segundos com um segundo de contexto em cada lado.

## Sequência padrão

1. ClearVoice reduz o ruído. O programa recupera o nível da fala da entrada pela razão entre os percentis 95 de RMS em janelas de 50 ms.
2. O perfil estima ganhos em 49 bandas a cada 10 ms com base no nível, nos harmônicos e no ruído. A tabela `restoration/sala-profile.npz` guarda coeficientes agregados, fase e coerência. O ajuste original usou 14 trechos de 16 segundos da mesma captação, separados do minuto de teste. Para outro microfone ou voz, avalie primeiro uma amostra.
3. A voz restaurada entra perto de −18,6 LUFS na Sala Plus, que controla a dinâmica e acrescenta uma sala curta.
4. O Timbre C ajusta corpo e presença. O arquivo final busca −19 LUFS e respeita o teto de −1 dBTP.

## Diagnóstico

`restore.py` e `master.py` têm o mesmo fluxo padrão. Use `--master none` para exportar a restauração sem a sala e sem o acabamento. Para isolar um método, use `--engine profile` ou `--engine clearvoice`. Esses modos omitem o Timbre C. Somente o modo profile aceita `--distant INÍCIO-FIM` em segundos para tratar uma fala distante com ClearVoice.

O modo experimental `--engine resemble` requer também `uv pip install --no-deps resemble-enhance==0.0.1` e `python -m restoration.fetch ../Podcast/Lab/models --engine resemble`.

Para testar a cadeia completa com os arquivos locais de referência, execute `python test.py ../Podcast/Original-120-180.wav ../Podcast/Timbre/C.wav`. O teste verifica a proteção contra sobrescrita e exige erro RMS pelo menos 55 dB abaixo da referência. Acrescente `--long` para uma segunda execução com dois minutos.
