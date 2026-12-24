# Listening notes

The restoration filter adjusts 49 frequency bands every 10 ms. It uses speech level, harmonics and the estimated noise floor. The master evens out volume, softens sharp "s" sounds and adds room reverb with a 365 ms decay at −19 dB RMS relative to the voice.

The installer verifies the model’s SHA-256 checksum. To store the model elsewhere, replace `../Podcast/Lab/models` in the download command and pass the same directory to `master.py --models`.

## Compare the finishing EQ

Run these commands on the same minute of raw speech, then listen at matched loudness.

```sh
./master.py minute.wav --strength 0   -o minute-room.wav
./master.py minute.wav --strength 0.5 -o minute-light.wav
./master.py minute.wav --strength 1   -o minute-full.wav
```

The first version keeps the room effect. The second halves each EQ adjustment in dB. The third uses the [full curve](timbre.py), including +6 dB at 94 Hz, +3.2 dB at 125 Hz, −1.35 dB at 1.65 kHz and −0.45 dB at 6 kHz.

If word endings disappear, run `./master.py minute.wav --master none -o restored.wav` to hear the restored voice before mastering. EQ can't bring back missing syllables.

## Original listening test

The local master had about 3.2 dB less energy at 100–150 Hz and 1.3 dB more at 1.5–2.2 kHz than the Adobe reference. Those differences guided the finishing EQ for this recording.

The test files are private. These paths are relative to the repository on the original Mac.

| File | Version |
| --- | --- |
| `../Podcast/Timbre/A.wav` | Master before finishing EQ |
| `../Podcast/Timbre/B.wav` | Bass boost only |
| `../Podcast/Timbre/C.wav` | Full finishing EQ, 60 seconds, −19.0 LUFS and −2.3 dBTP |
| `../Podcast/Timbre/D.wav` | Adobe reference |

With the original files, the first command checks the finishing EQ. The second checks the full process from the raw recording.

```sh
python test_timbre.py ../Podcast/Timbre/A.wav ../Podcast/Timbre/C.wav
python test.py ../Podcast/Original-120-180.wav ../Podcast/Timbre/C.wav
```
