"""An adaptive equalizer calibrated on other passages from this recording.

A profile contains only aggregate filter coefficients. No speech is generated.
All time-frequency gains apply to the source's own complex STFT.
"""
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

RATE = 48000
WIDTH = 3072
HOP = 480
BANDS = np.array([
    0, 62, 94, 110, 126, 142, 158, 174, 190, 210, 235, 260, 285, 315, 350,
    390, 440, 495, 555, 630, 710, 800, 900, 1000, 1150, 1320, 1520, 1750,
    2000, 2300, 2650, 3000, 3450, 3950, 4500, 5050, 5700, 6400, 7200, 8000,
    9000, 10000, 11200, 12500, 14000, 16000, 19000, 22000, 24000,
])
FREQ = np.fft.rfftfreq(WIDTH, 1 / RATE)
POSITION = np.interp(FREQ, BANDS, np.arange(len(BANDS)))
TRIANGLES = np.maximum(0, 1 - np.abs(POSITION[None] - np.arange(len(BANDS))[:, None])).astype('f')
DEFAULT = Path(__file__).with_name('sala-profile.npz')


def db(power):
    return 10 * np.log10(np.maximum(power, 1e-15))


def spectrum(x):
    return signal.stft(x, fs=RATE, nperseg=WIDTH, noverlap=WIDTH - HOP)[2]


def powers(z):
    return TRIANGLES @ (np.abs(z) ** 2)


def features(energy):
    """Local level, attack, harmonic context and distance from the noise floor."""
    band = db(energy)
    floor = np.percentile(band, 15, axis=1, keepdims=True)
    columns = [np.ones_like(energy), (band + 50) / 20]
    measures = [
        db(energy.sum(0)),
        db(energy[(BANDS > 220) & (BANDS < 500)].sum(0)),
        db(energy[(BANDS >= 500) & (BANDS <= 2500)].sum(0)),
        db(energy[BANDS >= 2200].sum(0)),
        db(energy[(BANDS >= 100) & (BANDS <= 220)].sum(0)),
        band,
        band[np.minimum(np.searchsorted(BANDS, BANDS * 2), len(BANDS) - 1)],
        band[np.minimum(np.searchsorted(BANDS, BANDS * 3), len(BANDS) - 1)],
    ]
    for measure in measures:
        level = (measure + 45) / 20
        columns.extend([level, np.maximum(level, 0), np.maximum(level - .7, 0),
                        np.maximum(level - 1.3, 0)])
        delta = ndimage.gaussian_filter1d(level, 3, axis=-1) - level
        columns.extend([delta, np.maximum(delta, 0)])
    columns.extend([np.tanh((band - floor - 6) / 6), np.tanh((band - floor - 12) / 8)])
    return np.stack(np.broadcast_arrays(*columns), axis=2).astype('f')


class AdaptiveEQ:
    rate = RATE

    def __init__(self, path=DEFAULT):
        with np.load(path, allow_pickle=False) as coefficients:
            self.coef = coefficients['coef'].astype('f')
            phase = coefficients['phase']
            coherence = coefficients['coherence']
        # Correct stable phase differences only where the examples agree.
        reliable = np.clip((coherence - .35) / .5, 0, 1)
        angle = np.interp(FREQ, BANDS, phase * reliable)
        self.rotation = np.exp(1j * angle).astype('complex64')[:, None]

    def __call__(self, x):
        n = len(x)
        if n < WIDTH:
            x = np.pad(x, (0, WIDTH - n))
        z = spectrum(x)
        energy = powers(z)
        curve = np.einsum('ftc,fc->ft', features(energy), self.coef)
        # Compensate for the tendency of log-domain fitting to understate
        # the bass in voiced frames. Do not lift the rumble during pauses.
        voice = np.clip((db(energy.sum(0)) + 37) / 20, 0, 1)
        trim = np.interp(BANDS, [0, 86, 120, 145, 175, 206, 235], [0, 0, 1.1, 2.1, 6.4, 6, 0])
        curve += trim[:, None] * voice
        curve -= 1.4 * np.clip((-38 - db(energy.sum(0))) / 6, 0, 1)
        ceiling = np.interp(BANDS, [0, 62, 95, 120, 180, 220, 250, 900, 4000, 12000, 15000, 24000],
                            [-20, -17, -2, 8, 8, -2, -5, -3, -4, -5, -15, -25])
        np.clip(curve, -33, ceiling[:, None], out=curve)
        curve = ndimage.gaussian_filter1d(curve, .9, axis=1)
        gain = TRIANGLES.T @ curve
        np.power(10., gain * .05, out=gain)
        z *= gain
        z *= self.rotation
        y = signal.istft(z, fs=RATE, nperseg=WIDTH, noverlap=WIDTH - HOP)[1]
        return y[:n]
