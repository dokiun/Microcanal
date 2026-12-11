#!/usr/bin/env python3
"""Grafica perfiles de velocidad y temperatura desde superficies en postProcessing."""
import argparse
import base64
import os
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

os.environ.setdefault('MPLCONFIGDIR', '/tmp/matplotlib-cache')
import matplotlib.pyplot as plt
from matplotlib import colors
from matplotlib.collections import LineCollection
import numpy as np

PROJECT = Path(__file__).resolve().parents[1]


def latest_surface(case):
    root = case / 'postProcessing' / 'cuttingPlanesFluid'
    available = []
    for path in root.glob('*/right.vtp'):
        try:
            time = float(path.parent.name)
        except ValueError:
            continue
        if np.isfinite(time):
            available.append((time, path))
    if not available:
        raise FileNotFoundError(f'No se encontró ningún archivo <tiempo>/right.vtp en {root}.')
    return max(available, key=lambda item: item[0])


def array(element, byte_order, header_type):
    types = {'Float32': 'f4', 'Float64': 'f8', 'Int32': 'i4', 'Int64': 'i8', 'UInt32': 'u4', 'UInt64': 'u8'}
    if element is None or element.get('type') not in types:
        raise ValueError('Falta un array requerido o su tipo VTK no está soportado.')
    endian = '<' if byte_order == 'LittleEndian' else '>'
    dtype = np.dtype(endian + types[element.get('type')])
    encoding = element.get('format', 'ascii')
    if encoding == 'ascii':
        result = np.fromstring(element.text or '', sep=' ', dtype=dtype)
    elif encoding == 'binary':
        raw = base64.b64decode(''.join((element.text or '').split()))
        header_format = endian + ('Q' if header_type == 'UInt64' else 'I')
        size = struct.calcsize(header_format)
        if len(raw) < size:
            raise ValueError('Cabecera binaria VTK incompleta.')
        length = struct.unpack_from(header_format, raw)[0]
        actual = len(raw) - size
        # Algunos VTP de OpenFOAM indican en connectivity un tamaño cuatro
        # veces mayor que los bytes escritos; se valida después con offsets.
        foam_connectivity = element.get('Name') == 'connectivity' and length == 4 * actual
        if actual != length and not foam_connectivity:
            raise ValueError('Datos VTK comprimidos o incompletos; se requiere VTP sin compresión.')
        result = np.frombuffer(raw, dtype=dtype, offset=size)
    else:
        raise ValueError(f'Formato VTK no soportado: {encoding}.')
    components = int(element.get('NumberOfComponents', '1'))
    return result.reshape(-1, components) if components > 1 else result


def load_surface(path):
    root = ET.parse(path).getroot()
    if root.get('compressor'):
        raise ValueError('El VTP está comprimido; se requiere un archivo sin compresión.')
    byte_order = root.get('byte_order', 'LittleEndian')
    header_type = root.get('header_type', 'UInt32')
    piece = root.find('./PolyData/Piece')
    if piece is None:
        raise ValueError('El archivo no contiene una superficie PolyData.')
    def read(query):
        return array(piece.find(query), byte_order, header_type)
    points = read('./Points/DataArray')
    conn = read('./Polys/DataArray[@Name="connectivity"]').astype(int)
    ends = read('./Polys/DataArray[@Name="offsets"]').astype(int)
    field = next((name for name in ('U', 'U.liquid')
                  if piece.find(f'./CellData/DataArray[@Name="{name}"]') is not None), None)
    if field is None:
        raise ValueError(f'{path} no contiene U ni U.liquid en CellData.')
    velocity = read(f'./CellData/DataArray[@Name="{field}"]')
    temp_field = next((name for name in ('T', 'T.liquid')
                       if piece.find(f'./CellData/DataArray[@Name="{name}"]') is not None), None)
    if temp_field is None:
        raise ValueError(f'{path} no contiene T ni T.liquid en CellData.')
    temperature = read(f'./CellData/DataArray[@Name="{temp_field}"]')
    if (points.ndim != 2 or points.shape[1] != 3 or velocity.shape != (len(ends), 3)
            or temperature.shape != (len(ends),)):
        raise ValueError('Las dimensiones de los puntos, polígonos, velocidad o temperatura no son válidas.')
    if not len(ends) or ends[-1] != len(conn) or np.any(conn < 0) or np.any(conn >= len(points)):
        raise ValueError('La conectividad de la superficie VTP no es válida.')
    starts = np.r_[0, ends[:-1]]
    if np.any(ends <= starts) or not np.isfinite(velocity).all() or not np.isfinite(temperature).all():
        raise ValueError('La superficie contiene polígonos, velocidades o temperaturas inválidos.')
    centers = np.array([points[conn[start:end]].mean(axis=0) for start, end in zip(starts, ends)])
    if np.ptp(points[:, 0]) > 1e-8:
        raise ValueError('La superficie seleccionada no es un plano de simetría a x constante.')
    return centers, velocity, temperature, field


def profiles_from_surface(centers, velocity, temperature, count):
    # Cada superficie es una malla de caras: se eligen las columnas axiales
    # más cercanas a posiciones equidistantes y se mantienen los valores de cara.
    z_key = np.round(centers[:, 2], 9)
    zs = np.unique(z_key)
    if len(zs) < count:
        raise ValueError(f'Solo hay {len(zs)} posiciones axiales disponibles; reduce --perfiles.')
    indices = np.unique([np.argmin(abs(zs - target)) for target in np.linspace(zs[0], zs[-1], count)])
    if len(indices) != count:
        raise ValueError('No se pudieron seleccionar perfiles axiales distintos.')
    profiles = []
    for index in indices:
        mask = z_key == zs[index]
        order = np.argsort(centers[mask, 1])
        xyz = centers[mask][order]
        vel = velocity[mask][order]
        if len(xyz) < 3 or np.any(np.diff(xyz[:, 1]) <= 0):
            raise ValueError('La sección no tiene una malla rectangular de caras compatible.')
        profiles.append(np.column_stack((xyz, vel, temperature[mask][order])))
    return profiles

def plot(case, profiles, time, field, reference_temperature):
    velocities = np.concatenate([a[:, 5] for a in profiles])
    lo, hi = min(0.0, velocities.min()), max(0.0, velocities.max())
    if hi <= lo:
        raise ValueError('El campo de velocidad axial es nulo en todos los perfiles.')
    norm = colors.Normalize(vmin=lo, vmax=hi)
    cmap = plt.get_cmap('rainbow')
    max_abs = max(abs(lo), abs(hi))
    centers = [float(np.mean(a[:, 2])) * 1000 for a in profiles]
    width = min(np.diff(centers)) * 0.75 / max_abs
    temperatures = np.concatenate([a[:, 6] for a in profiles])
    temp_lo, temp_hi = temperatures.min(), temperatures.max()
    if temp_lo == temp_hi:
        temp_lo -= 0.5
        temp_hi += 0.5
    temp_norm = colors.Normalize(vmin=temp_lo, vmax=temp_hi)
    temp_offset = max(abs(temperatures - reference_temperature))
    temp_width = min(np.diff(centers)) * 0.75 / temp_offset if temp_offset else 0
    fig, ax = plt.subplots(figsize=(12, 5.5), layout='constrained')
    for center, data in zip(centers, profiles):
        y = data[:, 1] * 1e6
        u = data[:, 5]
        # Cada segmento horizontal representa la magnitud y el signo de Uz.
        segments = np.stack((np.column_stack((np.full(len(y), center), y)),
                             np.column_stack((center + u * width, y))), axis=1)
        ax.add_collection(LineCollection(segments, array=u, cmap=cmap, norm=norm, linewidths=2.2))
        ax.axvline(center, color='#a1a9b2', linewidth=0.5, zorder=0)
        temp = data[:, 6]
        temp_segments = np.stack((np.column_stack((np.full(len(y), center), y)),
                                  np.column_stack((center - (temp - reference_temperature) * temp_width, y))), axis=1)
        ax.add_collection(LineCollection(temp_segments, array=temp, cmap='inferno', norm=temp_norm, linewidths=2.2))
    ax.autoscale_view()
    ax.margins(x=0.025, y=0.08)
    ax.grid(axis='y', alpha=0.22)
    ax.set_xlabel('Posición longitudinal z [mm]')
    ax.set_ylabel('Posición transversal y [µm]')
    ax.set_title(f'Perfiles de temperatura y velocidad axial | {case.name}\n'
                 f't = {time * 1000:.3f} ms · plano de simetría derecho',
                 loc='left', fontsize=12)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    fig.colorbar(sm, ax=ax, label='Velocidad axial $U_z$ [m/s]', pad=0.025)
    temp_sm = plt.cm.ScalarMappable(norm=temp_norm, cmap='inferno')
    temp_sm.set_array([])
    fig.colorbar(temp_sm, ax=ax, label='Temperatura [K]', pad=0.025)
    output = case / 'plots' / 'perfiles_velocidad_longitudinal.png'
    output.parent.mkdir(exist_ok=True)
    fig.savefig(output, dpi=250, facecolor='white')
    plt.close(fig)
    return output


def main():
    parser = argparse.ArgumentParser(
        description='Grafica perfiles longitudinales de velocidad axial y temperatura.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''Ejemplo, desde la raíz del proyecto:
  python3 scripts/plot_velocity_profiles.py 01CamiosDeGeometria/Microcanal08Re800
  python3 scripts/plot_velocity_profiles.py 01CamiosDeGeometria/Microcanal08Re800 --perfiles 6

Lee el último right.vtp de postProcessing/cuttingPlanesFluid en el plano de
simetría derecho y guarda la figura en plots/ del caso. Los perfiles representan
valores de las caras, no promedios de sección. Las barras de temperatura muestran
la diferencia con la referencia; el color indica la temperatura absoluta.''')
    parser.add_argument('caso', help='Ruta del caso, relativa a la raíz del proyecto o absoluta')
    parser.add_argument('--perfiles', type=int, default=11, help='Número de perfiles axiales (por defecto: 11)')
    parser.add_argument('--temp-referencia', type=float, default=300.0,
                        help='Temperatura de referencia de las barras en K (por defecto: 300)')
    args = parser.parse_args()
    if args.perfiles < 2 or not np.isfinite(args.temp_referencia):
        parser.error('Se requieren al menos dos perfiles y una temperatura de referencia finita.')
    case = Path(args.caso).expanduser()
    case = (case if case.is_absolute() else PROJECT / case).resolve()
    if not case.is_dir():
        parser.error(f'No existe la carpeta del caso: {case}')
    try:
        time, surface = latest_surface(case)
        centers, velocity, temperature, field = load_surface(surface)
        profiles = profiles_from_surface(centers, velocity, temperature, args.perfiles)
        output = plot(case, profiles, time, field, args.temp_referencia)
        print(f'Caso: {case.name} | tiempo de postProcessing: {time * 1000:.6g} ms | campo: {field}')
        print(f'Superficie: {surface}')
        print(f'Gráfica: {output}')
    except (ValueError, FileNotFoundError, ET.ParseError) as exc:
        parser.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
