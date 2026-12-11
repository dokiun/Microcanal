# Transferencia de calor en microcanales

Simulaciones OpenFOAM de transferencia de calor conjugada entre un microcanal de silicio y agua. El proyecto reúne casos de validación, variaciones de la sección del canal y herramientas para comparar su respuesta térmica e hidráulica.

![Banner](imgs/Presentacion.png)

## Geometría y casos

La geometría de referencia tiene una envolvente de **0,30 × 0,40 × 5 mm**, una pieza sólida en forma de I y dos medios canales laterales. Por simetría, el canal completo de referencia mide 0,15 × 0,30 mm y tiene un diámetro hidráulico de 200 µm. La dirección longitudinal es **z**.

<table>
  <tr><th>Geometría tridimensional</th><th>Vista longitudinal</th></tr>
  <tr>
    <td><img src="imgs/Microcanal.png" alt="Geometría tridimensional del microcanal" width="100%"></td>
    <td><img src="imgs/Longitudinal.png" alt="Vista longitudinal del microcanal" width="100%"></td>
  </tr>
</table>

### Estructura de carpetas

El proyecto se organiza como un árbol de casos. Los nombres con llaves agrupan carpetas similares:

```text
Microcanal/
├── 00ValidacionPaper/
│   └── MicrocanalRe{100,400,800}V{1,2,3}/  Casos de validación
├── 01CamiosDeGeometria/
│   ├── Microcanal{08,10,12}Re800/           Cambios de sección
│   ├── Microcanal{08,10,12}Re800_fine/      Versiones de malla refinada
│   └── MicrocanalRe800_CG*/                 Otras geometrías exploradas
├── 02Geometry_twoflow/                      Geometría de dos flujos
├── STL_geometrias/                          Geometrías STL adicionales
├── scripts/                                 Análisis y gráficas en Python
├── imgs/                                    Imágenes del proyecto
├── plots/                                   Gráficas comparativas
└── README.md                                Descripción y resultados
```

Dentro de un caso, como `Microcanal08Re800/`, el contenido principal es:

```text
Microcanal08Re800/
├── 0/
│   ├── fluid/             Campos y condiciones iniciales del fluido
│   └── solid/             Campos y condiciones iniciales del sólido
├── geometry/              STL y preparación geométrica
├── constant/
│   ├── fluid/             Propiedades y malla de la región fluida
│   └── solid/             Propiedades y malla de la región sólida
├── system/
│   ├── controlDict        Solver, tiempos y funciones de seguimiento
│   ├── paradaTemperatura  Criterio de parada por temperatura
│   ├── dataReduction      Promedios y otras magnitudes registradas
│   ├── cuttingPlanes      Superficies para visualizar resultados
│   └── nuSampling         Probes y flujo para calcular Nu local
├── postProcessing/        Datos de seguimiento y superficies calculadas
├── processor*/            Datos de cada partición en una ejecución paralela
├── plots/                 Gráficas y datos procesados del caso
├── logs/                  Registros de mallado y ejecución
├── AllmeshSTL             Genera y comprueba la malla
├── Allrun                 Ejecuta la simulación
└── Microcanal.foam        Abre el caso en ParaView
```

La estructura puede variar entre casos. Las carpetas de resultados, mallas y archivos `.foam` son generados y están excluidos de Git.

### Cambio de geometría del canal

El cambio consiste en ensanchar cada **medio canal lateral**, de forma simétrica, manteniendo la envolvente exterior y la altura del canal. Las cotas de los dibujos están en milímetros: 0,08, 0,10 y 0,12 mm equivalen a **80, 100 y 120 µm**, respectivamente.

<table>
  <tr><th>Microcanal 08</th><th>Microcanal 10</th><th>Microcanal 12</th></tr>
  <tr>
    <td><img src="imgs/Microcanal08.png" alt="Sección del microcanal 08" width="100%"></td>
    <td><img src="imgs/Microcanal10.png" alt="Sección del microcanal 10" width="100%"></td>
    <td><img src="imgs/Microcanal12.png" alt="Sección del microcanal 12" width="100%"></td>
  </tr>
</table>

Al reflejar cada mitad en su plano de simetría se obtiene un canal rectangular completo de altura 300 µm. Con `Dh = 2 · ancho · altura / (ancho + altura)`, su diámetro hidráulico aumenta así:

| Caso | Ancho de medio canal | Ancho del canal completo | Diámetro hidráulico | Volumen sólido [m³] | Volumen fluido [m³] | Sólido / fluido |
|---|---:|---:|---:|---:|---:|---:|
| 08 | 80 µm | 160 µm | 208,70 µm | 3,6 × 10⁻¹⁰ | 2,4 × 10⁻¹⁰ | 1,50 |
| 10 | 100 µm | 200 µm | 240,00 µm | 3,0 × 10⁻¹⁰ | 3,0 × 10⁻¹⁰ | 1,00 |
| 12 | 120 µm | 240 µm | 266,67 µm | 2,4 × 10⁻¹⁰ | 3,6 × 10⁻¹⁰ | 0,67 |

Al ensanchar el fluido se reduce el ancho de la parte central sólida. En los casos 08, 10 y 12, la relación de volumen sólido a fluido es, respectivamente, mayor, igual y menor que uno. El Reynolds del nombre es nominal: al cambiar la geometría también cambia el caudal necesario para esa condición.

En los casos de referencia, la entrada está a 300 K y la salida a 101.325 Pa. Se aplica a la base un gradiente de temperatura de 7.692,31 K/m, equivalente a un flujo de 10⁶ W/m² con conductividad del sólido de 130 W/(m·K). Las condiciones concretas y el solver deben comprobarse en `0/`, `constant/`, `system/` y `Allrun` de cada caso. Las variantes refinadas permiten comparar mallas; dos mallas por sí solas no demuestran independencia.

## Resultados

### Variación de Reynolds: casos de validación V3

Para la geometría de referencia se comparan los casos con Reynolds nominal **100, 400 y 800**. Las figuras de cada caso muestran la evolución de las temperaturas de base, pared y fluido, la caída de presión, el coeficiente convectivo y el número de Nusselt. Los ejes se ajustan independientemente y los tiempos disponibles son distintos.

<table>
  <tr><th>Re 100</th><th>Re 400</th><th>Re 800</th></tr>
  <tr>
    <td><img src="00ValidacionPaper/MicrocanalRe100V3/plots/resultados_ghani_mcrc.png" alt="Resultados de validación para Reynolds 100" width="100%"></td>
    <td><img src="00ValidacionPaper/MicrocanalRe400V3/plots/resultados_ghani_mcrc.png" alt="Resultados de validación para Reynolds 400" width="100%"></td>
    <td><img src="00ValidacionPaper/MicrocanalRe800V3/plots/resultados_ghani_mcrc.png" alt="Resultados de validación para Reynolds 800" width="100%"></td>
  </tr>
</table>

En estas simulaciones, al aumentar Reynolds disminuye la temperatura de la base y aumenta la caída de presión. Las siguientes comparaciones muestran la caída de presión y el producto del factor de fricción aparente por el Reynolds nominal:

<table>
  <tr><th>Caída de presión</th><th>Factor de fricción aparente</th></tr>
  <tr>
    <td><img src="plots/comparacion_caida_presion_re.png" alt="Caída de presión frente a Reynolds nominal" width="100%"></td>
    <td><img src="plots/comparacion_f_app_re.png" alt="Factor de fricción aparente por Reynolds nominal" width="100%"></td>
  </tr>
</table>

#### Nusselt local

Las figuras muestran el último perfil guardado de los casos **Re 100, 400 y 800**. Los ejes verticales tienen escalas diferentes.

<table>
  <tr><th>Re 100 V3</th><th>Re 400 V3</th><th>Re 800 V3</th></tr>
  <tr>
    <td><img src="00ValidacionPaper/MicrocanalRe100V3/plots/NuLocal.png" alt="Nusselt local, Re 100 V3" width="100%"></td>
    <td><img src="00ValidacionPaper/MicrocanalRe400V3/plots/NuLocal.png" alt="Nusselt local, Re 400 V3" width="100%"></td>
    <td><img src="00ValidacionPaper/MicrocanalRe800V3/plots/NuLocal.png" alt="Nusselt local, Re 800 V3" width="100%"></td>
  </tr>
</table>

El cálculo usa `Nu(z) = q'' · Dh / [k(Tb) · (Tw − Tb)]`, con `Dh = 0,2 mm`. Aquí `Tb` es la temperatura en la línea central, no la temperatura media ponderada por flujo; `Tw` es la temperatura local de pared y `q''` se aproxima como uniforme a partir del flujo integral dividido por el área de interfaz. Estas hipótesis deben tenerse en cuenta al interpretar los perfiles.

### Cambios de geometría: reducción de la sección sólida

#### Temperatura en las secciones transversales

Los cortes comparan las tres geometrías 08, 10 y 12 a Reynolds nominal 800, con diferentes proporciones de volumen sólido y fluido.

![Comparación de temperatura para tres cambios de geometría](imgs/CambiosDeGeometria.png)

#### Comparación de temperaturas

Las gráficas muestran la evolución temporal de las temperaturas del fluido, la base y la pared para los casos **08, 10 y 12**. En la base, la temperatura es menor para 08 y mayor para 12 en los intervalos mostrados.

<table>
  <tr><th>Fluido</th><th>Base</th><th>Pared</th></tr>
  <tr>
    <td><img src="plots/comparacion_temperatura_fluido.png" alt="Comparación de temperatura del fluido" width="100%"></td>
    <td><img src="plots/comparacion_temperatura_base.png" alt="Comparación de temperatura de la base" width="100%"></td>
    <td><img src="plots/comparacion_temperatura_pared.png" alt="Comparación de temperatura de la pared" width="100%"></td>
  </tr>
</table>

#### Nusselt local

Los perfiles de los casos **08, 10 y 12 a Re nominal 800** se calculan con los probes y el flujo de calor de cada caso. Los últimos tiempos comunes disponibles son **27,27 ms** para 08 y 10, y **13,64 ms** para 12; por eso las figuras no representan el mismo instante y no bastan para concluir que se haya alcanzado el estado estacionario. Los ejes verticales se ajustan por separado.

<table>
  <tr><th>Microcanal 08</th><th>Microcanal 10</th><th>Microcanal 12</th></tr>
  <tr>
    <td><img src="01CamiosDeGeometria/Microcanal08Re800/plots/NuLocal.png" alt="Nusselt local del microcanal 08" width="100%"></td>
    <td><img src="01CamiosDeGeometria/Microcanal10Re800/plots/NuLocal.png" alt="Nusselt local del microcanal 10" width="100%"></td>
    <td><img src="01CamiosDeGeometria/Microcanal12Re800/plots/NuLocal.png" alt="Nusselt local del microcanal 12" width="100%"></td>
  </tr>
</table>

Se usa `Nu(z) = q'' · Dh / [k · (Tw − Tb)]`, con el diámetro hidráulico de cada geometría y la conductividad constante del modelo del fluido. El flujo `q''` se aproxima como uniforme, dividiendo el flujo integral entre el área de interfaz. `Tb` es la temperatura medida en la línea de probes `x = 112,5 µm, y = 0`, y `Tw` la de la pared inferior en esa misma posición transversal: no son temperaturas medias de sección. La línea de probes es la misma para las tres geometrías y no coincide necesariamente con el centro de cada medio canal.

#### Perfiles longitudinales de velocidad y temperatura

La visualización en ParaView combina cortes longitudinales de temperatura y perfiles de velocidad en distintas posiciones axiales. Las escalas de color identifican la temperatura y la magnitud de velocidad.

![Temperatura y perfiles de velocidad a lo largo del canal](imgs/PerfilDeVelocidad.png)

Los perfiles de velocidad axial y temperatura del fluido de los casos 08, 10 y 12 se toman en las mismas posiciones del plano de simetría derecho. En cada posición, la velocidad se representa hacia la derecha y el incremento de temperatura respecto a 300 K hacia la izquierda. Cada figura corresponde al último instante disponible en `postProcessing`, que es diferente para cada caso; las escalas de color se ajustan por separado.

![Perfiles de temperatura y velocidad del microcanal 08](01CamiosDeGeometria/Microcanal08Re800/plots/perfiles_velocidad_longitudinal.png)

![Perfiles de temperatura y velocidad del microcanal 10](01CamiosDeGeometria/Microcanal10Re800/plots/perfiles_velocidad_longitudinal.png)

![Perfiles de temperatura y velocidad del microcanal 12](01CamiosDeGeometria/Microcanal12Re800/plots/perfiles_velocidad_longitudinal.png)

## Análisis de resultados

- **Validación: variación de Reynolds.** Para la geometría de referencia del Paper, aumentar el Reynolds nominal de 100 a 400 y 800 reduce la temperatura media final de la base aproximadamente de **59 °C** a **45 °C** y **41 °C**. El Nu global estimado aumenta, mientras que la caída de presión cerca de 1 ms pasa aproximadamente de **1,6 kPa** a **7,6 kPa** y **18,4 kPa**. Re 800 mantiene la base más fría en estos resultados, pero requiere mayor presión para impulsar el fluido.

- **Cambios de geometría: reducción de la sección sólida.** Al pasar de 08 a 12, el canal se ensancha y disminuye el volumen de la parte sólida. En el intervalo temporal común de las simulaciones, la temperatura media de la base es menor en **08**, intermedia en **10** y mayor en **12**. Para las condiciones estudiadas, reducir la sección sólida no disminuyó la temperatura de la base; la comparación también involucra cambios en diámetro hidráulico y caudal, pues el Reynolds es nominalmente 800 en los tres casos.

  Los perfiles estimados de Nu local conservan una forma similar: son mayores cerca de la entrada y disminuyen hacia la salida. A los **13,64 ms**, tiempo común de los tres, los valores en la salida son aproximadamente **6,41**, **6,28** y **5,99** para 08, 10 y 12. Faltaría estudiar el comportamiento del coeficiente convectivo `h = Nu · k / Dh`.

  Los perfiles de velocidad y temperatura muestran cómo se desarrolla la velocidad axial: es menor cerca de las paredes y mayor hacia el centro de la altura del canal. La temperatura del fluido aumenta principalmente cerca de las paredes y su distribución evoluciona hacia la salida. Las figuras representan valores sobre el plano de simetría, no promedios de toda la sección, y cada caso se muestra en su estado estacionario.

## Características técnicas del código

- **Generación de malla desde STL.** `AllmeshSTL` comprueba el STL del sólido, lo convierte de milímetros a metros y extrae sus aristas. `blockMesh` crea la malla de fondo; `snappyHexMesh` la ajusta a la geometría y `topoSet` identifica las zonas sólida y fluida. Luego `splitMeshRegions` separa las regiones y crea la interfaz; en el fluido se añaden capas y refinamiento. Finalmente `checkMesh` verifica ambas regiones. Los informes quedan en `logs/` y el archivo `Microcanal.foam` permite abrir el caso en ParaView. Para las mallas refinadas, consulta también `MALLA_FINE.md` en cada caso.

- **Criterio de parada por temperatura.** En los casos 08, 10 y 12 y sus versiones `_fine`, `system/controlDict` incluye `system/paradaTemperatura`. En cada paso, esta función calcula la temperatura media ponderada por área de la interfaz sólida `solid_to_fluid`. Si la diferencia entre el máximo y el mínimo de esa media durante los últimos **5 ms simulados** es menor de **0,05 K**, escribe los resultados y detiene la simulación. Al reiniciar, debe llenarse nuevamente la ventana de 5 ms. Si no se cumple el criterio, la ejecución puede terminar al alcanzar `endTime`: 50 ms en los casos base y 30 ms en los `_fine`. Este criterio evalúa una temperatura media; no comprueba por sí solo la convergencia de todos los campos.

- **Ejecución de un caso.** Con OpenFOAM cargado, entra a la carpeta del caso. `AllmeshSTL` genera y verifica la malla; `Allrun` está preparado para ejecutarse en modo `serial` o `parallel`:

  ```bash
  cd 01CamiosDeGeometria/Microcanal08Re800_fine
  bash AllmeshSTL
  bash Allrun parallel
  ```

  `AllmeshSTL` reemplaza las mallas regionales existentes; si ya están listas, no es necesario repetirlo. En las versiones `_fine`, `run_fine_30ms.slurm` invoca `chtMultiRegionFoam` y puede enviarse con `sbatch run_fine_30ms.slurm` en un clúster Slurm configurado; el script evita sobrescribir una descomposición existente.

- **Gráficas y análisis.** Los scripts requieren Python 3, NumPy, Matplotlib y los datos indicados en cada ayuda. Desde la raíz del proyecto, usa `-h` para consultar qué hace cada uno, sus argumentos, ejemplos y archivos de entrada y salida:

  ```bash
  python3 scripts/plot_velocity_profiles.py -h
  python3 scripts/calculate_nulocal.py -h
  python3 scripts/plot_results.py -h
  python3 scripts/compare_cases.py -h
  python3 scripts/compare_friction.py -h
  ```

Para visualizar un caso en ParaView, abre su archivo `.foam` y selecciona `fluid` y `solid`. Las salidas generadas de OpenFOAM, como `postProcessing/`, `processor*/`, mallas, logs y archivos `.foam`, están excluidas de Git y pueden requerir una ejecución o transferencia previa.
