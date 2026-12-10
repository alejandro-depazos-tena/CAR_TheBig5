# Laboratorio 2 · Dónde está la evidencia de cada requisito

Cada requisito del enunciado ([PROG] programación, [MED] medición, [RAZ] razonamiento),
con el código, los datos y el apartado de la memoria donde se cumple. Las cifras no se
repiten aquí: están en `docs/tablas_lab2.md` (generado desde los CSV) y en la memoria.

## Ejercicio 1 · Referencia secuencial y arnés de verificación

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [PROG] Referencia en `float`, conmutable a `double` recompilando | `include/termo.h` (`typedef real`, `-DUSA_DOUBLE`), `src/comun/termo.c`, `src/ejercicio1/termo_seq.c` | `resultados/compilacion.txt` | 1.2 |
| [MED] Tiempos float/double, N = 2048, 4096, 8192, 300 pasos | `scripts/ejecutar_ej1.sh` | `ejercicio1/precision.csv`, `precision.png` | 1.3 |
| [RAZ] Predicción del cociente (bytes) y lo que se pierde en precisión | — | ídem | 1.4 |
| [PROG] Firma de tres números en `double` y por qué no basta uno | `firma_acumula`, `firma_ok` en `termo.c` | — | 1.2 |
| [PROG] Comparador con tolerancia como parámetro | `src/ejercicio1/verifica.c` | — | 1.2 |
| [MED] Caso trivial 8 × 8, una iteración, a mano | — | `ejercicio1/salida_ej1.txt` | 1.3 |
| [MED] Tiempos de partida (modo 0 y modo 1) | `ejecutar_ej1.sh` | `ejercicio1/partida.csv` | 1.3 |
| [RAZ] Secuencial frente a OpenMP con un hilo | — | `ejercicio1/omp_un_hilo.csv` | 1.4 |

## Ejercicio 2 · Verificación numérica

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [MED] Tabla de firmas (seq, OMP 1/4/8, MPI 1/4/8, GPU), dos modos | `scripts/ejecutar_ej2.sh` | `ejercicio2/firmas.csv`, `verificacion.csv` | 2.3 |
| [RAZ] Tolerancia derivada del épsilon de `float` | — | — | 2.4 |
| [MED] La comparación mal hecha (float frente a double con la tolerancia del Lab 1) | `verifica.c` | `ejercicio2/mala_comparacion.csv` | 2.3, 2.4 |
| [RAZ] Exacto frente a aproximado: predicción y contraste | — | ídem | 2.3, 2.4 |
| [MED] Reparto que no divide (N = 1000 / 7, N = 1001 / 6) | — | `ejercicio2/reparto_no_divide.csv` | 2.3 |
| [MED] La misma ejecución cinco veces | — | `ejercicio2/repetibilidad.csv` | 2.3 |

## Ejercicio 3 · MPI

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [PROG] Reparto 1D equilibrado y su fórmula | `src/ejercicio3/termo_mpi.c` | — | 3.2 |
| [PROG] Halos, extremos con `MPI_PROC_NULL`, sin interbloqueo | `intercambia` en `termo_mpi.c` | — | 3.2 |
| [PROG] Firma global sin contar filas dos veces | `termo_mpi.c` (`MPI_Reduce`) | — | 3.2 |
| [MED] Fracción de comunicación, P = 1…12, N = 2048 y N = 8192 | `scripts/ejecutar_ej3.sh` | `ejercicio3/comunicacion.csv`, `comunicacion.png` | 3.3 |
| [RAZ] Superficie frente a volumen | — | ídem + `pingpong.csv` | 3.4 |
| [RAZ] Bandas frente a bloques (cuatro piezas, volumen 1D/2D) | — | `pingpong_1d_2d.png` | 3.4 |
| Reto: variante con solape (`Irecv`/`Isend`) | `termo_mpi.c variante=solape` | `comunicacion.csv` | 3.3, 3.4 |

## Ejercicio 4 · CUDA

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [PROG] Kernel, T iteraciones en la GPU, `CUDA_CHECK` | `src/ejercicio4/termo_cuda.cu` | — | 4.2 |
| [MED] Subida, cálculo y bajada con eventos, % de transferencia | `scripts/ejecutar_ej4.sh` | `ejercicio4/fases.csv`, `fases.png` | 4.3 |
| [MED] Geometría del bloque (≥ 6, con 32×8, 16×16 y ancho < 32) | ídem | `ejercicio4/bloques.csv`, `bloques.png` | 4.3, 4.4 |
| [MED] Coste de lanzar | `src/ejercicio6/techos_gpu.cu` | `ejercicio4/gpu_lanzamiento_bus.csv`, `coste_lanzamiento.png` | 4.3, 4.4 |
| [RAZ] Punto de cruce con transferencias | — | `ejercicio7/barrido.csv`, `punto_de_cruce.png` | 4.3, 4.4 |
| [RAZ] Honestidad del kernel (exp rápida / precisa) | `exp=rapida` / `exp=precisa` | `fases.csv`, `ejercicio2/verificacion.csv` | 4.4 |

## Ejercicio 5 · Escalabilidad

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [MED] Fuerte: OpenMP 1–24, MPI 1–12, dos modos, base secuencial | `scripts/ejecutar_ej5.sh` | `ejercicio5/fuerte.csv`, `fuerte_speedup.png`, `fuerte_eficiencia.png` | 5.3 |
| [MED] Techo real (aritmética en registros) en la misma gráfica | `src/ejercicio5/techo_cpu.c` | `ejercicio5/techo_calculo.csv` | 5.3 |
| [RAZ] Descomposición del hueco (hardware / programa) | — | ídem | 5.3, 5.4 |
| [MED] Débil, N = N₁·√p | `ejecutar_ej5.sh` | `ejercicio5/debil.csv`, `debil.png` | 5.3, 5.4 |
| [RAZ] Las dos preguntas, la discrepancia entre modos y la limitación del experimento débil | — | — | 5.4 |
| [MED] Variabilidad con 12 trabajadores (OpenMP e híbrido alternados) | `scripts/ejecutar_comprobaciones.sh` | `comprobaciones/omp_hibrido.csv` | 5.4 |

## Ejercicio 6 · Roofline

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [RAZ] Cuenta a mano y convenio (exp = 4 op; 12 B CPU, 8 B GPU) | `analisis_lab2.py` (`OPS`, `BYTES_*`) | — | 6.3 |
| [MED] Los cuatro techos medidos | `techo_cpu.c`, `techos_gpu.cu`, `scripts/ejecutar_ej6.sh` | `ejercicio6/techos_cpu.csv`, `techos_gpu.csv`, `stream_cpu.csv` | 6.3 |
| [MED] Diagrama con ≥ 4 puntos medidos | `graficas_lab2.py` | `ejercicio6/puntos.csv`, `roofline.png` | 6.3 |
| [MED] Límite de `expf` con llamadas independientes, medido junto al punto | `techo_cpu.c` (`exp_indep`), `scripts/ejecutar_comprobaciones.sh` | `comprobaciones/expf.csv`, `puntos_modo1.csv` | 6.4 |
| [RAZ] Diagnóstico y consecuencia práctica | — | — | 6.4 |
| [RAZ] El punto en `double` y el cociente del Ej. 1 | — | `roofline_precision.png` | 6.4 |
| [RAZ] Predicción de la ventaja de la GPU | — | — | 6.4 |

## Ejercicio 7 · Comparación y conclusión

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [MED] Gráfica con las cuatro versiones (GPU con transferencias) | `scripts/ejecutar_ej7.sh` | `ejercicio7/barrido.csv`, `comparacion.png` | 7.3 |
| [RAZ] Recomendación por tamaño y modo con su «depende de» | — | — | 7.4 |
| [RAZ] Al menos dos resultados que no nos favorecen | — | — | 7.4 |
| [RAZ] Autocrítica y afirmación de portada | — | — | 7.4 y portada |

## Reto · Híbrido MPI + OpenMP

| Requisito | Código | Datos | Memoria |
|---|---|---|---|
| [PROG] Híbrido desde el mismo fuente | `termo_mpi.c` compilado con `-fopenmp` → `bin/termo_hibrido` | `reto/verificacion.csv` | 8.2 |
| [MED] Todos los repartos de 12 y de 8 trabajadores | `scripts/ejecutar_reto.sh` | `reto/hibrido.csv`, `hibrido.png` | 8.3 |
| [RAZ] ¿Hay un reparto mejor que los extremos? | — | — | 8.4 |

## Entregables transversales

- Órdenes exactas de compilación: `scripts/compilar.sh` → `resultados/compilacion.txt` (memoria, Metodología).
- Arnés de medida (repeticiones, agregación, calentamiento): `scripts/comun.sh` y la cabecera de cada CSV (Metodología).
- Ficha de reproducibilidad (máquina, versiones, estado antes y después): `scripts/entorno.sh` → `resultados/ficha_reproducibilidad.txt`.
- Todas las salidas de consola, con su orden: `resultados/ejercicioN/salida_ejN.txt`.
