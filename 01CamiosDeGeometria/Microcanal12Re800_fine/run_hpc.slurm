#!/bin/bash
#SBATCH --job-name=Microcanal12Re800_fine
#SBATCH --partition=hpc-long
#SBATCH --time=72:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=5
#SBATCH --cpus-per-task=1
#SBATCH --mem=32G
#SBATCH --output=logs/slurm-%x-%j.out
#SBATCH --error=logs/slurm-%x-%j.err

set -eo pipefail

cd "${SLURM_SUBMIT_DIR}"
mkdir -p logs
module load openfoam/2506
set +e
set +u
source "$WM_PROJECT_DIR/etc/bashrc"
source_status=$?
set -u
set -e
if [[ "$source_status" -ne 0 ]]; then
    echo "Aviso: etc/bashrc terminó con estado $source_status; se validarán los comandos." >&2
fi
set -u

for command_name in chtMultiRegionFoam checkMesh decomposePar; do
    command -v "$command_name" >/dev/null || exit 1
done

echo "Nodo: $(hostname)"
echo "Trabajo: ${SLURM_JOB_ID}"
echo "Directorio: ${PWD}"
echo "Tareas: ${SLURM_NTASKS}"

checkMesh -constant -region fluid > logs/log.checkMesh.fluid 2>&1
checkMesh -constant -region solid > logs/log.checkMesh.solid 2>&1

decomposePar -allRegions -force \
    > "logs/decomposePar-${SLURM_JOB_ID}.log" 2>&1

# Esperar a que el monitor ignore las salidas antiguas antes de iniciar el solver.
monitor_ready="logs/.monitor-ready-${SLURM_JOB_ID}"
python3 monitor_estabilidad.py "$monitor_ready" > "logs/estabilidad-${SLURM_JOB_ID}.log" 2>&1 &
monitor_pid=$!
cleanup_monitor() {
    kill "$monitor_pid" 2>/dev/null || true
    wait "$monitor_pid" 2>/dev/null || true
    # Preparar el caso para una ejecución posterior si se solicitó la parada.
    python3 -c 'from pathlib import Path; import re; p=Path("system/controlDict"); s=p.read_text(); p.write_text(re.sub(r"(?m)^(\s*stopAt\s+)writeNow(\s*;)", r"\1endTime\2", s))'
    rm -f "$monitor_ready"
}
trap cleanup_monitor EXIT
while [[ ! -f "$monitor_ready" ]]; do
    kill -0 "$monitor_pid" 2>/dev/null || { echo "No pudo iniciar el monitor" >&2; exit 1; }
    sleep 1
done
mpirun -np "${SLURM_NTASKS}" chtMultiRegionFoam -parallel \
    > logs/log.chtMultiRegionFoam 2>&1
