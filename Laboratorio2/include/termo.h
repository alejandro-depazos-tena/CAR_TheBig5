/* TermoHPC II - Definiciones comunes a las cuatro versiones (Laboratorio 2).
 *
 * La usan la referencia secuencial, OpenMP, MPI y CUDA (en CUDA, solo la parte
 * del anfitrion: inicializacion, firma y volcado). La implementacion esta en
 * src/comun/termo.c y se compila con las mismas opciones en todas las versiones.
 */
#ifndef TERMO_H
#define TERMO_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* --- precision: float por defecto, double recompilando ------------------- */
/* El Laboratorio 1 trabajaba en double. Aqui se usa float, pero el tipo se
   declara UNA sola vez para poder volver atras sin tocar el resto: es lo que
   permite medir cuanto se gana con el cambio (Ejercicio 1). */
#ifdef USA_DOUBLE
typedef double real;
#define EXP_REAL exp          /* exponencial de la biblioteca en el tipo */
#define NOMBRE_REAL "double"
#else
typedef float real;
#define EXP_REAL expf
#define NOMBRE_REAL "float"
#endif

/* --- definicion del problema, comun a las cuatro versiones --------------- */
#define T_CALIENTE ((real)100.0)  /* borde superior */
#define T_AMBIENTE ((real)20.0)   /* resto de bordes, interior inicial y T0 */
#define ARR_BETA   ((real)0.004)  /* pendiente de la exponencial (modo 1) */

/* Rellena la fila GLOBAL gi de una malla de N columnas. Que sea por filas
   no es un capricho: es lo que permite que cada proceso de MPI inicialice
   solo las suyas y salga el mismo estado inicial que en secuencial. */
void heat_init_fila(real *fila, int N, int gi);

/* Actualiza una fila interior completa (columnas 1..N-2).
   modo 0 = media lisa;  modo 1 = ponderada por la conductividad.
   La usan igual el secuencial, el de OpenMP y el de MPI. */
void heat_fila(real *dst, const real *arr, const real *cen,
               const real *aba, int N, int modo);

/* --- verificacion -------------------------------------------------------- */
/* Tres componentes acumuladas SIEMPRE en double, aunque el campo sea float.
   norma2 acumula la suma de cuadrados; la norma euclidea es sqrt(norma2). */
typedef struct { double suma; double norma2; double maxabs; } firma_t;

void   firma_inicia(firma_t *f);
void   firma_acumula(firma_t *f, const real *u, size_t n);
int    firma_ok(firma_t a, firma_t b, double tol);
double firma_error_rel(firma_t a, firma_t ref);   /* mayor de los tres */
double firma_norma(firma_t f);                     /* sqrt(norma2) */

/* --- arnes: tiempos, argumentos y volcado del campo ---------------------- */
double reloj_monotono(void);              /* clock_gettime(CLOCK_MONOTONIC) */
void   resume_tiempos(const double *t, int n,
                      double *tmin, double *tmed, double *tmax);
int    lee_entero(const char *texto, long minimo, long maximo, long *valor);
const char *opcion(int argc, char **argv, int desde, const char *clave);

/* Volcado binario del campo final: cabecera + N*N valores del tipo real. */
int volcado_escribe(const char *ruta, const real *u, int N, int iters, int modo);

/* Una fila del CSV comun a todas las versiones. Los campos que no aplican a
   una version van a NAN (o a 0 en bx/by) y salen vacios en el CSV, para que
   las salidas de los cuatro programas se puedan juntar en una sola tabla. */
typedef struct {
    const char *version;      /* secuencial, openmp, mpi, hibrido, cuda */
    const char *variante;     /* bloqueante/solape, exp rapida/precisa, ... */
    int N, iters, modo, procesos, hilos, bx, by, reps;
    double t_min, t_med, t_max;          /* segundos, sobre las repeticiones */
    double t_comm, frac_comm;            /* MPI: tiempo en el intercambio */
    double t_subida, t_calculo, t_bajada; /* CUDA: las tres fases */
    firma_t firma;
} resultado_t;

void resultado_inicia(resultado_t *r, const char *version, const char *variante);
void resultado_cabecera(void);
void resultado_imprime(const resultado_t *r);

#ifdef __cplusplus
}
#endif

#endif /* TERMO_H */
