#!/bin/bash
#SBATCH --job-name=Microcanal08Re800_fine
#SBATCH --partition=hpc-long
#SBATCH --time=72:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=5
#SBATCH --cpus-per-task=1
#SBATCH --mem=32G
#SBATCH --output=logs/slurm-%x-%j.out
#SBATCH --error=logs/slurm-%x-%j.err
set -eo pipefail
test -f system/controlDict
export LC_ALL=C
module load openfoam/2506
set +e
set +u
source "$WM_PROJECT_DIR/etc/bashrc"
status=$?
set -u
set -e
if [[ "$status" -ne 0 ]]; then echo "Aviso: bashrc terminó con estado $status" >&2; fi
for cmd in chtMultiRegionFoam decomposePar; do command -v "$cmd" >/dev/null; done
if [[ -d processor0 ]]; then echo "Ya existe processor0; se evita sobrescribir resultados" >&2; exit 1; fi
decomposePar -allRegions > "logs/decomposePar-${SLURM_JOB_ID}.log" 2>&1
mpirun -np "$SLURM_NTASKS" chtMultiRegionFoam -parallel > "logs/chtMultiRegionFoam-${SLURM_JOB_ID}.log" 2>&1
