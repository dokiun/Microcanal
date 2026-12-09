# Malla refinada: Microcanal08Re800_fine

Este caso conserva la física y los contornos de Microcanal08Re800. La malla base usa 68 × 68 × 142 celdas en vez de 64 × 64 × 128: un 25,24 % más en la malla de fondo. El número final puede variar por el ajuste a la geometría y las capas. Se conservan dos capas y se reduce la primera altura nominal de 2 a 1,85 µm, aproximadamente en la misma proporción que el tamaño de celda de fondo.

Ejecutar `bash AllmeshSTL` con OpenFOAM cargado para regenerar la malla. El trabajo de Slurm usa cinco procesos. Comparar presión, temperaturas, flujo térmico y Nusselt una vez alcanzado el estado estacionario; dos mallas sirven como primera comparación, no establecen por sí solas independencia.

La comprobación local con OpenFOAM 2606 dio `Mesh OK` en ambas regiones. Malla original: 817,152 celdas; refinada: 1,022,400 celdas (25.12 % más). El refinamiento transversal posterior subdivide también las capas normales a x.
