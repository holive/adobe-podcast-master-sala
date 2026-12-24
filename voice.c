#include <Accelerate/Accelerate.h>
#include <stdio.h>
#include <math.h>
#define N 2048
#define H 256
#include "audio.h"
float w[N], r[N], i[N], eq[N], bass[N], box[N], sibil[N];
double bell(double hz, double f, double width) {
    double d = log2((hz + 0.1) / f) / width;
    return exp(-.5 * d * d);
}
double db(double v) {
    return 10 * log10(v + 1e-16);
}
double update(double old, double target, double attack, double release) {
    return old + (target - old) * (target < old ? attack : release);
}
double gain(double d) {
    return pow(10, d / 20);
}

int main(int argc, char **argv)
{
    open_audio(argc, argv);
    FFTSetup fft = vDSP_create_fftsetup(11, kFFTRadix2);
    DSPSplitComplex z = {r, i};
    vDSP_hann_window(w, N, vDSP_HANN_DENORM);
    for (int k = 0; k <= N / 2; k++) {
        double f = k * 48000. / N;
        bass[k] = bell(f, 145, .54);
        box[k] = bell(f, 456, .47);
        sibil[k] = f < 5650 ? bell(f, 5650, .45) : bell(f, 5650, 1.03);
        eq[k] = gain(7.8 * bass[k] + 1.2 * bell(f, 183, .26) - 3.5 * box[k]
                     + 1.3 * bell(f, 1590, .66) + .8 * bell(f, 2530, .4)
                     - 1.25 * sibil[k] - .8 * bell(f, 4780, .19))
                / sqrt(1 + pow(75 / (f + .01), 8));
    }
    // Ganhos dinâmicos em dB para graves, médios, sibilância e voz completa.
    double l = 0, m = 0, s = 0, c = 0;
    for (int64_t t = -N + H; t < L; t += H) {
        for (int j = 0; j < N; j++)
            r[j] = (t + j >= 0 && t + j < L) ? x[t + j] * w[j] : 0;
        memset(i, 0, sizeof i);
        vDSP_fft_zip(fft, &z, 1, 11, FFT_FORWARD);
        double a = 0, b = 0, h = 0, tot = 0;
        for (int k = 0; k <= N / 2; k++) {
            double p = (r[k] * r[k] + i[k] * i[k]) * eq[k] * eq[k] * 2 / N / N / .375;
            if (k <= 9)
                a += p;
            if (k >= 14 && k <= 27)
                b += p;
            if (k >= 176 && k <= 425)
                h += p;
            tot += p;
        }
        l = update(l, -fmin(4, fmax(0, (db(a) + 23) * .56)), .42, .045);
        m = update(m, -fmin(3.4, fmax(0, (db(b) + 24) * .43)), .32, .06);
        s = update(s, -fmin(5.5, fmax(0, (db(h) + 31) * .49)), .65, .11);
        c = update(c, fmax(-4, fmin(2, (-20 - db(tot)) * .36)) * fmin(1, fmax(0, (db(tot) + 54) / 17)), .22, .036);
        for (int k = 0; k <= N / 2; k++) {
            double g = eq[k] * gain(c + l * bass[k] + m * box[k] + s * sibil[k]) / (3 * N);
            r[k] *= g;
            i[k] *= g;
            if (k && k < N / 2) {
                r[N - k] = r[k];
                i[N - k] = -i[k];
            }
        }
        vDSP_fft_zip(fft, &z, 1, 11, FFT_INVERSE);
        for (int j = 0; j < N; j++)
            if (t + j >= 0 && t + j < L)
                y[t + j] += r[j] * w[j];
    }
    finish();
}
