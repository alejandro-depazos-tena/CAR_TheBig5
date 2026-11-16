/* calor_sec.c - difusion de calor en una barra: la version secuencial, que es
   la referencia de correccion y de tiempo. Es el mismo problema de TermoHPC.
   gcc -O2 -Wall -Wextra -I../../include -o calor_sec calor_sec.c ; ./calor_sec
   (copiado del enunciado; solo cambia la ruta de crono.h al compilar) */
#include <stdio.h>
#include <stdlib.h>
#include "crono.h"

#define N     4000000   /* puntos de la barra */
#define PASOS 200       /* pasos de tiempo */
#define ALFA  0.2       /* difusividad, con ALFA <= 0.5 el metodo es estable */

/* Un paso: cada punto interior se acerca a la media de sus vecinos. */
void un_paso(const double *u, double *v, long desde, long hasta)
{
    for (long i = desde; i < hasta; i++)
        v[i] = u[i] + ALFA * (u[i - 1] - 2.0 * u[i] + u[i + 1]);
}

/* La barra empieza fria, con el extremo izquierdo caliente. */
void inicial(double *u, long n)
{
    for (long i = 0; i < n; i++) u[i] = 0.0;
    u[0] = 100.0;
}

int main(void)
{
    double *u = malloc(N * sizeof *u), *v = malloc(N * sizeof *v);
    if (!u || !v) { fprintf(stderr, "sin memoria\n"); return 1; }
    inicial(u, N);
    inicial(v, N);                  /* los extremos, tambien en v */

    double t0 = reloj();
    for (int p = 0; p < PASOS; p++) {
        un_paso(u, v, 1, N - 1);
        double *aux = u; u = v; v = aux;    /* lo calculado pasa a ser lo actual */
    }
    double t = reloj() - t0;

    double s = 0.0;
    for (long i = 0; i < N; i++) s += u[i];
    printf("%d puntos, %d pasos: %.4f s   suma = %.10e   u[1] = %.10e\n",
           N, PASOS, t, s, u[1]);
    free(u);
    free(v);
    return 0;
}
