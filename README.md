# Combinado C · Local podcast mastering

Turn a raw WAV or MP3 into a finished voice track with one command. The default chain runs on your Mac and needs no Adobe account, audio uploads, or paid API.

**ClearVoice → Adaptive restoration → Sala Plus → Timbre C**

The output is a **48 kHz, 24-bit mono WAV** with the original duration. The master targets **−19 LUFS** integrated and prioritizes a **−1 dBTP** true-peak ceiling.

## Master a recording

Run these commands from the repository root. On a new Mac, complete the [one-time setup](#one-time-setup) first.

```sh
source ../Podcast/Lab/.venv/bin/activate
./master.py "$HOME/Downloads/episode.wav" -o "$HOME/Downloads/episode-final.wav"
```

Start with the original recording. Running the chain again on a finished master doubles up the processing and room effect.

The command preserves the source and refuses to overwrite an existing file. Omit `-o` to save `episode-combinado-Sala-Plus-Timbre-C.wav` beside the input. The last line reports the final path, duration, integrated loudness, and true peak.

## One-time setup

Use macOS with Apple’s Command Line Tools, FFmpeg, and uv. The commands below create a Python 3.11 environment and download the ClearVoice model. The installer verifies its SHA-256 checksum. Once installed, processing runs offline on the CPU.

```sh
mkdir -p ../Podcast/Lab
uv venv --python 3.11 ../Podcast/Lab/.venv
source ../Podcast/Lab/.venv/bin/activate
uv pip install -r restoration/neural.txt
uv pip install --no-deps clearvoice==0.1.2
python -m restoration.fetch ../Podcast/Lab/models
python -m unittest restoration.test_local
```

Allow about 5 GB of temporary space per hour of audio. To keep the model elsewhere, replace the folder in the fetch command and pass the same folder to `master.py --models`.

## Tune the sound for a new voice

Start with a minute that includes quiet and loud speech, pauses, and clear consonants. The restoration profile was calibrated on one recording. A different voice, microphone, or room can change how much EQ sounds natural.

| Step | What it does |
| --- | --- |
| ClearVoice | Uses MossFormer2 SE 48K to reduce background noise. |
| Adaptive restoration | Adjusts 49 frequency bands every 10 ms using speech level, harmonics, and the estimated noise floor. |
| Sala Plus | Controls dynamics and sibilance, then adds a short room with a nominal 365 ms decay at −19 dB RMS relative to the voice. |
| Timbre C | Adds low-end body, eases forward mids, and slightly softens the highs. |

The default `--strength 1` applies the full Timbre C curve. If the voice already sounds full or the mic picks up strong plosives, compare these versions at matched loudness.

```sh
./master.py minute.wav --strength 0   -o minute-room.wav
./master.py minute.wav --strength 0.5 -o minute-light.wav
./master.py minute.wav --strength 1   -o minute-full.wav
```

Strength changes only the finishing EQ. At half strength, each gain in [the full curve](timbre.py) is halved in dB. Key points at full strength are +6 dB at 94 Hz, +3.2 dB at 125 Hz, −1.35 dB at 1.65 kHz, and −0.45 dB at 6 kHz.

Listen for natural vowel weight and clear word endings. If syllables disappear, use `./master.py minute.wav --master none -o restored.wav` to check the restoration before Sala Plus and Timbre C. EQ cannot bring back missing speech.

## One-minute listening reference

The approved full-EQ version is **C.wav**. It runs for 60 seconds and measures −19.0 LUFS integrated and −2.3 dBTP. The listening files stay outside Git. Paths below are relative to the repository root on the original workstation.

| Local file | Version |
| --- | --- |
| `../Podcast/Timbre/A.wav` | Combinado with Sala Plus, before finishing EQ |
| `../Podcast/Timbre/B.wav` | Bass-only EQ experiment |
| `../Podcast/Timbre/C.wav` | Full Timbre C EQ |
| `../Podcast/Timbre/D.wav` | Adobe comparison reference |

The bass-only experiment differs from the half-strength setting, which scales the entire curve. In the original comparison, A had about 3.2 dB less energy at 100–150 Hz and 1.3 dB more at 1.5–2.2 kHz than D. Those measurements guided the curve for C.

With the local recordings available, run the first test to verify the finishing EQ alone and the second to check the complete chain from the raw minute.

```sh
python test_timbre.py ../Podcast/Timbre/A.wav ../Podcast/Timbre/C.wav
python test.py ../Podcast/Original-120-180.wav ../Podcast/Timbre/C.wav
```

See the [restoration notes in Portuguese](RESTAURACAO.md) for additional diagnostic modes.
