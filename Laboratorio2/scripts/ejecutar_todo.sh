#!/usr/bin/env bash
# Laboratorio 2 · Campaña completa en UNA sola sesion: compila, registra la
# ficha de reproducibilidad, mide todos los ejercicios y el reto, y genera las
# graficas y las tablas. Uso (desde cualquier directorio):
#     bash Laboratorio2/scripts/ejecutar_todo.sh
# Dura unos 45 minutos. Portatil ENCHUFADO, modo de energia de maximo
# rendimiento, sin otras aplicaciones abiertas y sin usar el equipo mientras mide.
set -euo pipefail
S=$(dirname "$0")
INICIO=$SECONDS
echo "== Compilacion";                 bash "$S/compilar.sh"
echo "== Ficha de reproducibilidad";   bash "$S/entorno.sh" antes
for e in ej1 ej2 ej3 ej4 ej5 ej6 ej7 reto; do
    echo "== $e ($(date '+%T'))"
    bash "$S/ejecutar_$e.sh"
done
echo "== Ficha (estado al terminar)";  bash "$S/entorno.sh" despues
echo "== Graficas y tablas"
cd "$S/.."
"${PYTHON:-python3}" src/graficas_lab2.py todas
"${PYTHON:-python3}" src/tablas_lab2.py > docs/tablas_lab2.md
echo "Hecho: $(date '+%F %T'). Duracion total: $(( (SECONDS - INICIO) / 60 )) min."
