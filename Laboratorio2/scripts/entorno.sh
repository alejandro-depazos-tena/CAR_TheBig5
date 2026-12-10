#!/usr/bin/env bash
# Laboratorio 2 · Ficha de reproducibilidad: maquina, sistema, compiladores,
# versiones de MPI y CUDA, criterio de medida y ESTADO de la maquina (carga,
# alimentacion, modo de energia, procesos que mas CPU usan en Windows).
# Uso: bash Laboratorio2/scripts/entorno.sh [momento]   ('antes' o 'despues')
set -euo pipefail
source "$(dirname "$0")/comun.sh"
MOMENTO=${1:-antes}
F=$R/ficha_reproducibilidad.txt
[ "$MOMENTO" = "antes" ] && : > "$F"

info_windows() {
    local ps
    ps='$cpu = Get-CimInstance Win32_Processor | Format-List Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed | Out-String; '
    ps+='$eq = Get-CimInstance Win32_ComputerSystem | Format-List Manufacturer,Model,TotalPhysicalMemory | Out-String; '
    ps+='$gpu = Get-CimInstance Win32_VideoController | Format-List Name,DriverVersion | Out-String; '
    ps+='$bat = Get-CimInstance Win32_Battery | Format-List BatteryStatus,EstimatedChargeRemaining | Out-String; '
    ps+='$plan = powercfg /getactivescheme; '
    ps+='$k = Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes"; '
    ps+='$modo = switch ($k.ActiveOverlayAcPowerScheme) { "ded574b5-45a0-4f42-8737-46345c09c238" { "Maximo rendimiento" } "961cc777-2547-4f9d-8174-7d86181b8a7a" { "Maxima eficiencia energetica" } default { "Equilibrado (predeterminado)" } }; '
    ps+='$top = Get-Process | Sort-Object CPU -Descending | Select-Object -First 12 Name,Id,@{n="CPU_s";e={[math]::Round($_.CPU,1)}},@{n="MB";e={[math]::Round($_.WorkingSet64/1MB)}} | Format-Table -AutoSize | Out-String; '
    ps+='$apps = Get-Process | Where-Object { $_.MainWindowTitle -ne "" } | Select-Object Name,MainWindowTitle | Format-Table -AutoSize | Out-String; '
    ps+='[Console]::OutputEncoding = [Text.Encoding]::UTF8; '
    ps+='$eq; $cpu; $gpu; $bat; $plan; "Modo de energia con corriente (overlay AC): $modo"; "Aplicaciones con ventana abiertas:"; $apps; "Procesos con mas tiempo de CPU acumulado:"; $top'
    powershell.exe -NoProfile -Command "$ps" 2>/dev/null | tr -d '\r' | sed '/^[[:space:]]*$/d' \
        || echo "(no se pudo consultar el anfitrion Windows)"
    echo "(BatteryStatus: 2 = conectado a la corriente, 1 = descargando en bateria)"
}

{
    echo "======================================================================"
    echo "FICHA DE REPRODUCIBILIDAD · Laboratorio 2 · estado $MOMENTO de medir"
    echo "Fecha: $(date '+%F %T %z')"
    echo "======================================================================"
    if [ "$MOMENTO" = "antes" ]; then
        echo; echo "## Sistema"
        grep PRETTY_NAME /etc/os-release
        uname -srvmo
        echo; lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core|Socket|L1d|L2|L3|NUMA node0'
        echo; free -h
        echo; echo "## Compiladores y bibliotecas"
        gcc --version | head -1
        mpirun --version | head -1
        /usr/local/cuda/bin/nvcc --version | tail -1
        "$PY" --version
        "$PY" -c "import matplotlib, numpy; print('matplotlib', matplotlib.__version__, '· numpy', numpy.__version__)"
        echo; echo "## GPU"
        nvidia-smi --query-gpu=name,driver_version,compute_cap,memory.total,clocks.max.sm,clocks.max.mem,power.limit --format=csv
        echo; echo "## Opciones de compilacion: ver resultados/compilacion.txt"
        echo; echo "## Criterio de medida"
        echo "Repeticiones por punto: $REPS (3 en el barrido del Ejercicio 7 y en las secuenciales de la escalabilidad debil)."
        echo "Calentamiento: cada programa ejecuta antes min(10, T) iteraciones que se descartan."
        echo "Cada repeticion parte de la condicion inicial (inicializacion fuera del cronometro)."
        echo "Agregacion: MINIMO de las repeticiones (el ruido de una maquina compartida solo"
        echo "puede alargar una ejecucion); se publican tambien mediana y maximo (dispersion)."
        echo "Lanzador MPI: $MPIRUN"
        echo "Variables OMP_*: $(env | grep '^OMP_' || echo 'ninguna fijada')"
    fi
    echo; echo "## Estado de la maquina ($MOMENTO)"
    echo "Carga media de WSL (1, 5, 15 min): $(cut -d' ' -f1-3 /proc/loadavg)"
    nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,clocks.sm,clocks.mem,power.draw,pstate --format=csv
    if grep -qi microsoft /proc/version && command -v powershell.exe > /dev/null; then
        echo; echo "## Anfitrion Windows (WSL2)"
        info_windows
    fi
    echo
} >> "$F"
echo "Ficha ($MOMENTO) escrita en $F"
