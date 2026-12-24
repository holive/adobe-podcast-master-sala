# Podcast mastering for macOS

`master.py` cleans up a raw WAV or MP3 and saves a 48 kHz, 24-bit mono WAV of the same length. It uses ClearVoice to reduce background noise, evens out the voice and adds a little room reverb. Once you've downloaded the model, everything runs offline on your Mac's CPU.

## One-time setup

Install Apple's Command Line Tools, FFmpeg and uv. Run these commands from the repository root.

```sh
mkdir -p ../Podcast/Lab
uv venv --python 3.11 ../Podcast/Lab/.venv
source ../Podcast/Lab/.venv/bin/activate
uv pip install -r restoration/neural.txt
uv pip install --no-deps clearvoice==0.1.2
python -m restoration.fetch ../Podcast/Lab/models
python -m unittest restoration.test_local
```

## Master a recording

```sh
source ../Podcast/Lab/.venv/bin/activate
./master.py "$HOME/Downloads/episode.wav" -o "$HOME/Downloads/episode-final.wav"
```

The script keeps the original and won't overwrite an existing file. Omit `-o` to save the master beside the recording. Allow about 5 GB of temporary space per hour of audio.

The master targets −19 LUFS and keeps true peaks at or below −1 dBTP. The last line shows the output path, duration and measured levels.

## Try a minute first

We tuned the EQ on one recording. Pick a minute with both quiet and loud speech. If the voice sounds too bassy, try `--strength 0.5` to halve the finishing EQ. Use `--strength 0` to hear the same master without it.

[Listening notes and EQ comparisons](LISTENING.md) · [Restoration guide in Portuguese](RESTAURACAO.md)
