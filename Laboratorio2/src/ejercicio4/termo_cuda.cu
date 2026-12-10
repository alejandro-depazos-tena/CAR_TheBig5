/* TermoHPC II - Ejercicio 4: version CUDA (una hebra por casilla).
 *
 * - La rejilla de bloques cubre la malla N x N entera; cada hebra calcula sus
 *   indices con blockIdx/threadIdx (x = columna, y = fila) y las que caen
 *   fuera del interior no hacen nada.
 * - Las T iteraciones se hacen enteras en la GPU intercambiando punteros
 *   entre lanzamientos: una sola subida y una sola bajada.
 * - Se cronometran por separado, con eventos de CUDA, la subida (H2D, mas la
 *   copia en el dispositivo que da los bordes a la segunda malla), el calculo
 *   (los T lanzamientos) y la bajada (D2H).
 * - Cada repeticion vuelve a subir la condicion inicial desde h_ini, que no se
 *   modifica nunca: el resultado baja a OTRO array (h_res). Asi la segunda
 *   repeticion no empieza donde acabo la primera (el arnes que miente).
 * - Modo 1, dos variantes de la exponencial:
 *     exp=rapida  : __expf (unidad de funciones especiales) y el compilador
 *                   libre de fundir productos y sumas en FMA (lo habitual).
 *     exp=precisa : expf de CUDA (error maximo 2 ulp) y operaciones con
 *                   redondeo explicito (__fmul_rn/__fadd_rn): sin FMA, el
 *                   mismo orden y el mismo redondeo que el procesador.
 *
 * Compilar: gcc -O3 -march=native -std=c11 -ffp-contract=off -Iinclude
 *               -c src/comun/termo.c -o bin/termo_host.o
 *           nvcc -O3 -arch=sm_86 -Iinclude src/ejercicio4/termo_cuda.cu
 *               bin/termo_host.o -o bin/termo_cuda
 * Uso: termo_cuda N iteraciones modo [bx=32] [by=8] [reps=5] [calentamiento=10]
 *                 [exp=rapida|precisa] [mem=paginable|fijada] [volcado=f.bin]
 */
#include "termo.h"

#include <cuda_runtime.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Toda llamada a CUDA pasa por aqui: si falla, se dice donde y se para. */
#define CUDA_CHECK(llamada)                                                   \
    do {                                                                      \
        cudaError_t e_ = (llamada);                                           \
        if (e_ != cudaSuccess) {                                              \
            fprintf(stderr, "CUDA: %s fallo en %s:%d: %s\n", #llamada,        \
                    __FILE__, __LINE__, cudaGetErrorString(e_));              \
            exit(EXIT_FAILURE);                                               \
        }                                                                     \
    } while (0)

/* Variantes de la aritmetica segun el tipo (float por defecto). */
__device__ __forceinline__ float exp_rapida(float x) { return __expf(x); }
__device__ __forceinline__ double exp_rapida(double x) { return exp(x); }
__device__ __forceinline__ float exp_precisa(float x) { return expf(x); }
__device__ __forceinline__ double exp_precisa(double x) { return exp(x); }
__device__ __forceinline__ float mul_rn(float a, float b) { return __fmul_rn(a, b); }
__device__ __forceinline__ double mul_rn(double a, double b) { return __dmul_rn(a, b); }
__device__ __forceinline__ float add_rn(float a, float b) { return __fadd_rn(a, b); }
__device__ __forceinline__ double add_rn(double a, double b) { return __dadd_rn(a, b); }

template <int MODO, int PRECISA>
__global__ void jacobi(const real *__restrict__ u, real *__restrict__ v, int N)
{
    const int j = blockIdx.x * blockDim.x + threadIdx.x;  /* columna */
    const int i = blockIdx.y * blockDim.y + threadIdx.y;  /* fila */
    if (i < 1 || i > N - 2 || j < 1 || j > N - 2)
        return;                                   /* borde o fuera de la malla */
    const size_t k = (size_t)i * (size_t)N + (size_t)j;
    /* Las cuatro vecinas VIEJAS, en el orden del enunciado. */
    const real a = u[k - N], b = u[k + N], l = u[k - 1], r = u[k + 1];
    if (MODO == 0) {
        v[k] = (real)0.25 * (a + b + l + r);     /* misma expresion que en C */
    } else if (!PRECISA) {
        const real ka = exp_rapida(-ARR_BETA * (a - T_AMBIENTE));
        const real kb = exp_rapida(-ARR_BETA * (b - T_AMBIENTE));
        const real kl = exp_rapida(-ARR_BETA * (l - T_AMBIENTE));
        const real kr = exp_rapida(-ARR_BETA * (r - T_AMBIENTE));
        v[k] = (ka * a + kb * b + kl * l + kr * r) / (ka + kb + kl + kr);
    } else {
        const real ka = exp_precisa(mul_rn(-ARR_BETA, a - T_AMBIENTE));
        const real kb = exp_precisa(mul_rn(-ARR_BETA, b - T_AMBIENTE));
        const real kl = exp_precisa(mul_rn(-ARR_BETA, l - T_AMBIENTE));
        const real kr = exp_precisa(mul_rn(-ARR_BETA, r - T_AMBIENTE));
        const real num = add_rn(add_rn(add_rn(mul_rn(ka, a), mul_rn(kb, b)),
                                       mul_rn(kl, l)), mul_rn(kr, r));
        const real den = add_rn(add_rn(add_rn(ka, kb), kl), kr);
        v[k] = num / den;                        /* division IEEE (prec-div) */
    }
}

typedef void (*kernel_t)(const real *, real *, int);

static kernel_t elige_kernel(int modo, int precisa)
{
    if (modo == 0)
        return jacobi<0, 0>;
    return precisa ? jacobi<1, 1> : jacobi<1, 0>;
}

/* T lanzamientos con intercambio de punteros; devuelve la malla final. */
static real *itera(kernel_t k, real *d_u, real *d_v, int N, int iters,
                   dim3 rejilla, dim3 bloque)
{
    for (int t = 0; t < iters; ++t) {
        k<<<rejilla, bloque>>>(d_u, d_v, N);
        CUDA_CHECK(cudaGetLastError());           /* error de lanzamiento */
        real *tmp = d_u;
        d_u = d_v;
        d_v = tmp;
    }
    return d_u;
}

int main(int argc, char **argv)
{
    long N, iters, modo, bx = 32, by = 8, reps = 5, calent = 10;
    if (argc < 4 || !lee_entero(argv[1], 3, 46340, &N)
        || !lee_entero(argv[2], 1, 100000000, &iters)
        || !lee_entero(argv[3], 0, 1, &modo)) {
        fprintf(stderr, "Uso: %s N iteraciones modo [bx=32] [by=8] [reps=5] "
                        "[calentamiento=10] [exp=rapida|precisa] "
                        "[mem=paginable|fijada] [volcado=f.bin]\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *o;
    if (((o = opcion(argc, argv, 4, "bx")) && !lee_entero(o, 1, 1024, &bx))
        || ((o = opcion(argc, argv, 4, "by")) && !lee_entero(o, 1, 1024, &by))
        || bx * by > 1024) {
        fprintf(stderr, "Bloque no valido: bx*by debe ser <= 1024\n");
        return EXIT_FAILURE;
    }
    if ((o = opcion(argc, argv, 4, "reps")) && !lee_entero(o, 1, 1000, &reps))
        return EXIT_FAILURE;
    if ((o = opcion(argc, argv, 4, "calentamiento"))
        && !lee_entero(o, 0, 100000000, &calent))
        return EXIT_FAILURE;
    const char *e = opcion(argc, argv, 4, "exp");
    const int precisa = e != NULL && strcmp(e, "precisa") == 0;
    const char *m = opcion(argc, argv, 4, "mem");
    const int fijada = m != NULL && strcmp(m, "fijada") == 0;
    const char *volcado = opcion(argc, argv, 4, "volcado");

    int dispositivo = 0;
    cudaDeviceProp prop;
    CUDA_CHECK(cudaSetDevice(dispositivo));
    CUDA_CHECK(cudaGetDeviceProperties(&prop, dispositivo));
    int reloj_mem_khz = 0, bus_bits = 0;
    CUDA_CHECK(cudaDeviceGetAttribute(&reloj_mem_khz, cudaDevAttrMemoryClockRate, dispositivo));
    CUDA_CHECK(cudaDeviceGetAttribute(&bus_bits, cudaDevAttrGlobalMemoryBusWidth, dispositivo));

    const size_t celdas = (size_t)N * (size_t)N, bytes = celdas * sizeof(real);
    real *h_ini, *h_res;
    if (fijada) {
        CUDA_CHECK(cudaMallocHost((void **)&h_ini, bytes));
        CUDA_CHECK(cudaMallocHost((void **)&h_res, bytes));
    } else {
        h_ini = (real *)malloc(bytes);
        h_res = (real *)malloc(bytes);
        if (!h_ini || !h_res) {
            fprintf(stderr, "Sin memoria en el anfitrion\n");
            return EXIT_FAILURE;
        }
    }
    for (int gi = 0; gi < N; ++gi)
        heat_init_fila(h_ini + (size_t)gi * N, (int)N, gi);

    real *d_u, *d_v;
    CUDA_CHECK(cudaMalloc((void **)&d_u, bytes));
    CUDA_CHECK(cudaMalloc((void **)&d_v, bytes));
    cudaEvent_t ev[4];
    for (int q = 0; q < 4; ++q)
        CUDA_CHECK(cudaEventCreate(&ev[q]));

    const dim3 bloque((unsigned)bx, (unsigned)by);
    const dim3 rejilla((unsigned)((N + bx - 1) / bx), (unsigned)((N + by - 1) / by));
    const kernel_t k = elige_kernel((int)modo, precisa);

    /* Calentamiento: contexto, relojes de la GPU y primeras paginas. */
    if (calent > 0) {
        CUDA_CHECK(cudaMemcpy(d_u, h_ini, bytes, cudaMemcpyHostToDevice));
        CUDA_CHECK(cudaMemcpy(d_v, d_u, bytes, cudaMemcpyDeviceToDevice));
        (void)itera(k, d_u, d_v, (int)N, (int)(calent < iters ? calent : iters),
                    rejilla, bloque);
        CUDA_CHECK(cudaDeviceSynchronize());
    }

    double *ts = (double *)malloc((size_t)reps * 4 * sizeof(double));
    double *tot = (double *)malloc((size_t)reps * sizeof(double));
    for (long r = 0; r < reps; ++r) {
        CUDA_CHECK(cudaEventRecord(ev[0]));
        CUDA_CHECK(cudaMemcpy(d_u, h_ini, bytes, cudaMemcpyHostToDevice));
        CUDA_CHECK(cudaMemcpy(d_v, d_u, bytes, cudaMemcpyDeviceToDevice));
        CUDA_CHECK(cudaEventRecord(ev[1]));
        real *d_fin = itera(k, d_u, d_v, (int)N, (int)iters, rejilla, bloque);
        CUDA_CHECK(cudaEventRecord(ev[2]));
        CUDA_CHECK(cudaMemcpy(h_res, d_fin, bytes, cudaMemcpyDeviceToHost));
        CUDA_CHECK(cudaEventRecord(ev[3]));
        CUDA_CHECK(cudaEventSynchronize(ev[3]));
        float ms[3];
        for (int q = 0; q < 3; ++q)
            CUDA_CHECK(cudaEventElapsedTime(&ms[q], ev[q], ev[q + 1]));
        ts[4 * r + 0] = ms[0] * 1e-3;
        ts[4 * r + 1] = ms[1] * 1e-3;
        ts[4 * r + 2] = ms[2] * 1e-3;
        tot[r] = ts[4 * r] + ts[4 * r + 1] + ts[4 * r + 2];
    }

    char variante[64];
    snprintf(variante, sizeof variante, "%s%s",
             modo == 0 ? "media" : (precisa ? "exp_precisa" : "exp_rapida"),
             fijada ? "+fijada" : "");
    resultado_t res;
    resultado_inicia(&res, "cuda", variante);
    res.N = (int)N;
    res.iters = (int)iters;
    res.modo = (int)modo;
    res.bx = (int)bx;
    res.by = (int)by;
    res.reps = (int)reps;
    resume_tiempos(tot, (int)reps, &res.t_min, &res.t_med, &res.t_max);
    long mejor = 0;
    for (long r = 1; r < reps; ++r)
        if (tot[r] < tot[mejor])
            mejor = r;
    res.t_subida = ts[4 * mejor];
    res.t_calculo = ts[4 * mejor + 1];
    res.t_bajada = ts[4 * mejor + 2];
    firma_acumula(&res.firma, h_res + N, (size_t)(N - 2) * (size_t)N);

    printf("# TermoHPC II | CUDA | real=%s | reloj=cudaEventRecord/cudaEventElapsedTime\n",
           NOMBRE_REAL);
    printf("# GPU: %s, cc %d.%d, %d SM, bus %d bits, memoria a %d MHz (pico teorico %.1f GB/s)\n",
           prop.name, prop.major, prop.minor, prop.multiProcessorCount, bus_bits,
           reloj_mem_khz / 1000, 2.0 * reloj_mem_khz * 1e3 * (bus_bits / 8) / 1e9);
    printf("# N=%ld iteraciones=%ld modo=%ld bloque=%ldx%ld rejilla=%ux%u "
           "repeticiones=%ld calentamiento=%ld memoria_anfitrion=%s\n", N, iters,
           modo, bx, by, rejilla.x, rejilla.y, reps, calent,
           fijada ? "fijada" : "paginable");
    printf("# fases_s (subida/calculo/bajada) por repeticion =");
    for (long r = 0; r < reps; ++r)
        printf(" %.6f/%.6f/%.6f", ts[4 * r], ts[4 * r + 1], ts[4 * r + 2]);
    printf("\n");
    resultado_cabecera();
    resultado_imprime(&res);

    int ok = 1;
    if (volcado != NULL)
        ok = volcado_escribe(volcado, h_res, (int)N, (int)iters, (int)modo);

    for (int q = 0; q < 4; ++q)
        CUDA_CHECK(cudaEventDestroy(ev[q]));
    CUDA_CHECK(cudaFree(d_u));
    CUDA_CHECK(cudaFree(d_v));
    if (fijada) {
        CUDA_CHECK(cudaFreeHost(h_ini));
        CUDA_CHECK(cudaFreeHost(h_res));
    } else {
        free(h_ini);
        free(h_res);
    }
    free(ts);
    free(tot);
    return ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
