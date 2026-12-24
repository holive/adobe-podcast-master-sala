// Os arquivos temporários são mono, float32, 48 kHz.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static float *x, *y;
static int64_t L;

static void check(int failure, const char *message) {
    if (failure) { perror(message); exit(1); }
}

static void open_audio(int argc, char **argv) {
    if (argc != 3) exit(2);
    FILE *in = fopen(argv[1], "rb");
    check(!in, "entrada");
    check(fseeko(in, 0, SEEK_END), "tamanho");
    off_t bytes = ftello(in);
    if (bytes <= 0 || bytes % sizeof(float)) exit(2);
    L = bytes / sizeof(float);
    x = mmap(NULL, bytes, PROT_READ, MAP_PRIVATE, fileno(in), 0);
    check(x == MAP_FAILED, "mapa de entrada");
    fclose(in);
    FILE *out = fopen(argv[2], "w+bx");
    check(!out, "saída");
    check(ftruncate(fileno(out), bytes), "tamanho de saída");
    y = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_SHARED, fileno(out), 0);
    check(y == MAP_FAILED, "mapa de saída");
    fclose(out);
}

static void finish(void) {
    check(msync(y, L * sizeof(float), MS_SYNC), "gravação");
}
