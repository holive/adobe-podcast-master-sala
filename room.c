#include <stdio.h>
#include <math.h>
#include "audio.h"
float z[4096], buf[8][2048], lp[8];

int main(int argc, char **argv)
{
    open_audio(argc, argv);
    // Reflexões iniciais e oito linhas de atraso com realimentação.
    int lens[] = {1021, 1151, 1249, 1373, 1493, 1567, 1709, 1877};
    int early[] = {563, 697, 829, 947, 1193, 1291, 1427, 1583, 1801, 1973, 2137, 2357};
    double amp[] = {.48, .39, -.3, .32, .28, .24, -.23, .20, -.18, .17, .13, -.12};
    double fb[8], hi = 0, lo = 0, d = 0, w = 0;
    for (int j = 0; j < 8; j++)
        fb[j] = pow(.001, lens[j] / (48000 * .365));
    for (int64_t t = 0; t < L; t++) {
        hi += .023 * (x[t] - hi);
        lo += .48 * (x[t] - hi - lo);
        z[t % 4096] = lo;
        double e = 0, sum = 0, tail = 0;
        for (int j = 0; j < 12; j++)
            if (t >= early[j])
                e += amp[j] * z[(t - early[j]) % 4096];
        for (int j = 0; j < 8; j++) {
            double v = buf[j][t % lens[j]];
            lp[j] += .67 * (v - lp[j]);
            sum += lp[j];
            tail += j % 2 ? v : -v;
        }
        for (int j = 0; j < 8; j++)
            buf[j][t % lens[j]] = e * .34 + fb[j] * (lp[j] - .25 * sum);
        y[t] = e + .83 * tail;
        d += x[t] * x[t];
        w += y[t] * y[t];
    }
    double g = w > 0 ? sqrt(d / w) * pow(10, -19.0 / 20) : 0;
    for (int64_t t = 0; t < L; t++)
        y[t] = x[t] + g * y[t];
    finish();
}
