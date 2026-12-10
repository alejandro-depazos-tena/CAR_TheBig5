/* TermoHPC II - Ejercicios 4 y 6: techos medidos de la GPU.
 *
 *   lanzamiento : coste de lanzar un kernel vacio (Ejercicio 4), encadenado
 *                 (como en el bucle de iteraciones) y con espera a cada uno.
 *   ancho       : ancho de banda de la memoria de la GPU con un kernel de
 *                 copia (lee y escribe cada byte una vez) -> rampa del roofline.
 *   calculo     : FMA sobre registros, sin tocar memoria -> meseta del roofline.
 *   exp         : __expf y expf sobre registros (diagnostico del modo 1).
 *   pcie        : subida y bajada por el bus, memoria paginable y fijada.
 *
 * Compilar: nvcc -O3 -arch=sm_86 src/ejercicio6/techos_gpu.cu -o bin/techos_gpu
 * Uso: techos_gpu [lanzamiento|ancho|calculo|exp|pcie|todo]
 * Criterio: el mejor de 5 repeticiones tras un calentamiento.
 */
#include <cuda_runtime.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CUDA_CHECK(llamada)                                                   \
    do {                                                                      \
        cudaError_t e_ = (llamada);                                           \
        if (e_ != cudaSuccess) {                                              \
            fprintf(stderr, "CUDA: %s fallo en %s:%d: %s\n", #llamada,        \
                    __FILE__, __LINE__, cudaGetErrorString(e_));              \
            exit(EXIT_FAILURE);                                               \
        }                                                                     \
    } while (0)

#define REPS 5

static cudaEvent_t e0, e1;

static void empieza(void) { CUDA_CHECK(cudaEventRecord(e0)); }
static double termina(void)
{
    float ms;
    CUDA_CHECK(cudaEventRecord(e1));
    CUDA_CHECK(cudaEventSynchronize(e1));
    CUDA_CHECK(cudaEventElapsedTime(&ms, e0, e1));
    return ms * 1e-3;
}

__global__ void vacio(void) {}

__global__ void copia(const float4 *__restrict__ a, float4 *__restrict__ b, size_t n)
{
    for (size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x; i < n;
         i += (size_t)gridDim.x * blockDim.x)
        b[i] = a[i];
}

/* 8 acumuladores independientes por hebra: el planificador siempre tiene
   una FMA lista. Se escribe el resultado solo si sale un valor imposible,
   para que el compilador no pueda eliminar el bucle. */
__global__ void fma_registros(float *salida, int vueltas, float a, float b)
{
    float x0 = threadIdx.x, x1 = x0 + 1, x2 = x0 + 2, x3 = x0 + 3;
    float x4 = x0 + 4, x5 = x0 + 5, x6 = x0 + 6, x7 = x0 + 7;
#pragma unroll 4
    for (int k = 0; k < vueltas; ++k) {
        x0 = fmaf(x0, a, b); x1 = fmaf(x1, a, b); x2 = fmaf(x2, a, b); x3 = fmaf(x3, a, b);
        x4 = fmaf(x4, a, b); x5 = fmaf(x5, a, b); x6 = fmaf(x6, a, b); x7 = fmaf(x7, a, b);
    }
    const float s = x0 + x1 + x2 + x3 + x4 + x5 + x6 + x7;
    if (s == -1.0f)
        salida[0] = s;
}

template <int RAPIDA>
__global__ void exp_registros(float *salida, int vueltas)
{
    float x0 = 1.0f + threadIdx.x * 1e-6f, x1 = x0 + 0.1f, x2 = x0 + 0.2f, x3 = x0 + 0.3f;
#pragma unroll 4
    for (int k = 0; k < vueltas; ++k) {
        if (RAPIDA) {
            x0 = __expf(-0.004f * x0); x1 = __expf(-0.004f * x1);
            x2 = __expf(-0.004f * x2); x3 = __expf(-0.004f * x3);
        } else {
            x0 = expf(-0.004f * x0); x1 = expf(-0.004f * x1);
            x2 = expf(-0.004f * x2); x3 = expf(-0.004f * x3);
        }
    }
    const float s = x0 + x1 + x2 + x3;
    if (s == -1.0f)
        salida[0] = s;
}

static void lanzamiento(void)
{
    const int n = 20000;
    double mejor_cadena = 1e30, mejor_espera = 1e30;
    vacio<<<1, 1>>>();
    CUDA_CHECK(cudaDeviceSynchronize());
    for (int r = 0; r < REPS; ++r) {
        empieza();
        for (int q = 0; q < n; ++q)
            vacio<<<1, 1>>>();
        CUDA_CHECK(cudaGetLastError());
        const double t = termina() / n;
        if (t < mejor_cadena) mejor_cadena = t;
        empieza();
        for (int q = 0; q < n / 10; ++q) {
            vacio<<<1, 1>>>();
            CUDA_CHECK(cudaDeviceSynchronize());
        }
        const double t2 = termina() / (n / 10);
        if (t2 < mejor_espera) mejor_espera = t2;
    }
    printf("lanzamiento,encadenado,%d,%.9f,%.3f,us_por_kernel\n", n, mejor_cadena,
           mejor_cadena * 1e6);
    printf("lanzamiento,con_espera,%d,%.9f,%.3f,us_por_kernel\n", n / 10,
           mejor_espera, mejor_espera * 1e6);
}

static void ancho(void)
{
    const size_t bytes = (size_t)256 << 20;    /* 256 MiB por vector */
    const size_t n4 = bytes / sizeof(float4);
    float4 *a, *b;
    CUDA_CHECK(cudaMalloc((void **)&a, bytes));
    CUDA_CHECK(cudaMalloc((void **)&b, bytes));
    CUDA_CHECK(cudaMemset(a, 0, bytes));
    int sm;
    CUDA_CHECK(cudaDeviceGetAttribute(&sm, cudaDevAttrMultiProcessorCount, 0));
    const int bloques = sm * 16, hebras = 256;
    copia<<<bloques, hebras>>>(a, b, n4);
    CUDA_CHECK(cudaDeviceSynchronize());
    double mejor = 1e30;
    for (int r = 0; r < REPS; ++r) {
        empieza();
        copia<<<bloques, hebras>>>(a, b, n4);
        CUDA_CHECK(cudaGetLastError());
        const double t = termina();
        if (t < mejor) mejor = t;
    }
    printf("ancho,copia_256MiB,%zu,%.9f,%.2f,GB_s\n", 2 * bytes, mejor,
           2.0 * bytes / mejor / 1e9);
    CUDA_CHECK(cudaFree(a));
    CUDA_CHECK(cudaFree(b));
}

static void calculo(void)
{
    int sm;
    CUDA_CHECK(cudaDeviceGetAttribute(&sm, cudaDevAttrMultiProcessorCount, 0));
    const int bloques = sm * 32, hebras = 256, vueltas = 20000;
    float *s;
    CUDA_CHECK(cudaMalloc((void **)&s, sizeof(float)));
    fma_registros<<<bloques, hebras>>>(s, vueltas, 0.9999f, 0.0001f);
    CUDA_CHECK(cudaDeviceSynchronize());
    double mejor = 1e30;
    for (int r = 0; r < REPS; ++r) {
        empieza();
        fma_registros<<<bloques, hebras>>>(s, vueltas, 0.9999f, 0.0001f);
        CUDA_CHECK(cudaGetLastError());
        const double t = termina();
        if (t < mejor) mejor = t;
    }
    const double flops = 2.0 * 8.0 * vueltas * (double)bloques * hebras;
    printf("calculo,fma_float,%.0f,%.9f,%.1f,GFLOP_s\n", flops, mejor, flops / mejor / 1e9);
    CUDA_CHECK(cudaFree(s));
}

static void exponencial(void)
{
    int sm;
    CUDA_CHECK(cudaDeviceGetAttribute(&sm, cudaDevAttrMultiProcessorCount, 0));
    const int bloques = sm * 32, hebras = 256, vueltas = 4000;
    float *s;
    CUDA_CHECK(cudaMalloc((void **)&s, sizeof(float)));
    for (int rapida = 1; rapida >= 0; --rapida) {
        double mejor = 1e30;
        for (int r = 0; r <= REPS; ++r) {          /* la 0 es calentamiento */
            empieza();
            if (rapida)
                exp_registros<1><<<bloques, hebras>>>(s, vueltas);
            else
                exp_registros<0><<<bloques, hebras>>>(s, vueltas);
            CUDA_CHECK(cudaGetLastError());
            const double t = termina();
            if (r > 0 && t < mejor) mejor = t;
        }
        const double n = 4.0 * vueltas * (double)bloques * hebras;
        printf("exp,%s,%.0f,%.9f,%.1f,Gexp_s\n", rapida ? "__expf" : "expf", n,
               mejor, n / mejor / 1e9);
    }
    CUDA_CHECK(cudaFree(s));
}

static void pcie(void)
{
    const size_t bytes = (size_t)256 << 20;
    float *d, *pag, *fij;
    CUDA_CHECK(cudaMalloc((void **)&d, bytes));
    pag = (float *)malloc(bytes);
    CUDA_CHECK(cudaMallocHost((void **)&fij, bytes));
    memset(pag, 0, bytes);
    memset(fij, 0, bytes);
    float *h[2] = {pag, fij};
    const char *nom[2] = {"paginable", "fijada"};
    for (int q = 0; q < 2; ++q) {
        for (int sentido = 0; sentido < 2; ++sentido) {
            double mejor = 1e30;
            for (int r = 0; r <= REPS; ++r) {
                empieza();
                if (sentido == 0)
                    CUDA_CHECK(cudaMemcpy(d, h[q], bytes, cudaMemcpyHostToDevice));
                else
                    CUDA_CHECK(cudaMemcpy(h[q], d, bytes, cudaMemcpyDeviceToHost));
                const double t = termina();
                if (r > 0 && t < mejor) mejor = t;
            }
            printf("pcie,%s_%s,%zu,%.9f,%.2f,GB_s\n", sentido == 0 ? "subida" : "bajada",
                   nom[q], bytes, mejor, bytes / mejor / 1e9);
        }
    }
    CUDA_CHECK(cudaFree(d));
    CUDA_CHECK(cudaFreeHost(fij));
    free(pag);
}

int main(int argc, char **argv)
{
    const char *que = argc > 1 ? argv[1] : "todo";
    cudaDeviceProp prop;
    CUDA_CHECK(cudaGetDeviceProperties(&prop, 0));
    int reloj_mem, bus, reloj_sm;
    CUDA_CHECK(cudaDeviceGetAttribute(&reloj_mem, cudaDevAttrMemoryClockRate, 0));
    CUDA_CHECK(cudaDeviceGetAttribute(&bus, cudaDevAttrGlobalMemoryBusWidth, 0));
    CUDA_CHECK(cudaDeviceGetAttribute(&reloj_sm, cudaDevAttrClockRate, 0));
    CUDA_CHECK(cudaEventCreate(&e0));
    CUDA_CHECK(cudaEventCreate(&e1));
    printf("# techos de la GPU: %s, cc %d.%d, %d SM, reloj SM max %d MHz, bus %d bits, "
           "memoria %d MHz (pico de ficha %.1f GB/s; solo como referencia)\n",
           prop.name, prop.major, prop.minor, prop.multiProcessorCount,
           reloj_sm / 1000, bus, reloj_mem / 1000,
           2.0 * reloj_mem * 1e3 * (bus / 8) / 1e9);
    printf("# criterio: mejor de %d repeticiones tras calentamiento\n", REPS);
    printf("medida,variante,cantidad,tiempo_s,valor,unidad\n");
    const int todo = strcmp(que, "todo") == 0;
    if (todo || strcmp(que, "lanzamiento") == 0) lanzamiento();
    if (todo || strcmp(que, "ancho") == 0) ancho();
    if (todo || strcmp(que, "calculo") == 0) calculo();
    if (todo || strcmp(que, "exp") == 0) exponencial();
    if (todo || strcmp(que, "pcie") == 0) pcie();
    CUDA_CHECK(cudaEventDestroy(e0));
    CUDA_CHECK(cudaEventDestroy(e1));
    return EXIT_SUCCESS;
}
