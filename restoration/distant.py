"""Optional low-level dialogue correction for explicitly selected time ranges."""
from pathlib import Path

import numpy as np
from scipy import ndimage, signal
import soundfile as sf

from .engines import engine
from .profile import RATE, db


def read_intervals(text, duration):
    intervals = []
    for value in text:
        start, end = map(float, value.split('-'))
        if not 0 <= start < end <= duration or end - start < .5 or end - start > 120:
            raise ValueError('Select 0.5–120 seconds inside the recording')
        if intervals and start < intervals[-1][1]:
            raise ValueError('Time ranges must be in order with no overlap')
        intervals.append((start, end))
    return intervals


def enhance_quiet(clean):
    """Lift a distant voice while leaving gaps down and guarding against bursts."""
    highpass = signal.butter(3, 105, 'highpass', fs=RATE, output='sos')
    x = signal.sosfiltfilt(highpass, clean).astype('f')
    # Apply mild speech presence and attenuate stationary energy between syllables.
    frequencies, _, z = signal.stft(x, RATE, nperseg=1920, noverlap=1440)
    power = np.abs(z) ** 2
    floor = np.percentile(power, 17, axis=1, keepdims=True)
    smoothed = ndimage.gaussian_filter(power, (1, 1.3))
    attenuation = np.sqrt(np.clip(1 - 3.5 * floor / (smoothed + 1e-14), .07, 1))
    presence = np.interp(frequencies, [0, 180, 350, 800, 2400, 4700, 9000, 16000],
                         [0, 0, -1.3, 0, 2, 1, -2, -6])
    z *= attenuation * 10 ** (presence[:, None] / 20)
    levels = db(np.sum(abs(z) ** 2, axis=0) * 4 / 3)
    detector = ndimage.maximum_filter1d(levels, 7)
    curve = np.interp(detector, [-90, -64, -58, -52, -47, -42, -35, -28, -17, 0],
                      [-2, -1, 2, 13, 20, 18, 12, 5, -4, -10])
    smooth = ndimage.gaussian_filter1d(curve, 3.5)
    gain = np.minimum(smooth, -20 - detector)
    z *= 10 ** (gain[None] / 20)
    return signal.istft(z, fs=RATE, nperseg=1920, noverlap=1440)[1][:len(clean)]


def correct(source, restored, intervals, models, converter, renderer, temp):
    """Patch only selected sections of our temporary WAV. Leave source intact."""
    with sf.SoundFile(source) as original, sf.SoundFile(restored, 'r+') as output:
        if output.samplerate != RATE or output.channels != 1:
            raise ValueError('Distant dialogue requires mono 48 kHz')
        ranges = read_intervals(intervals, len(output) / RATE)
        with engine('clearvoice', models) as net:
            for j, (start, end) in enumerate(ranges):
                first, last = round(start * RATE), round(end * RATE)
                src_first = round(start * original.samplerate)
                src_last = round(end * original.samplerate)
                original.seek(src_first)
                x = original.read(src_last - src_first, dtype='float32', always_2d=True).mean(1)
                x = converter(x, original.samplerate, RATE)
                raw = Path(temp) / f'distant-{j}-src.wav'
                clean = Path(temp) / f'distant-{j}.wav'
                sf.write(raw, x, RATE, subtype='FLOAT')
                renderer(raw, clean, net, 'clearvoice')
                voice, _ = sf.read(clean, dtype='float32')
                y = enhance_quiet(voice)
                blend(output, y, first, last)


def blend(output, y, first, last):
    """Join a quiet passage to the existing track with 150 ms fades."""
    count = min(last - first, len(y))
    edge = min(count // 2, int(.15 * RATE))
    fade = .5 - .5 * np.cos(np.linspace(0, np.pi, edge))
    mix = np.ones(count, dtype='f')
    mix[:edge], mix[-edge:] = fade, fade[::-1]
    output.seek(first)
    dry = output.read(count, dtype='float32')
    output.seek(first)
    output.write(dry + mix * (y[:count] - dry))
