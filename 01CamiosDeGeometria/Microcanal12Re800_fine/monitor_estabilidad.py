#!/usr/bin/env python3
"""Detiene OpenFOAM tras una ventana estable de temperaturas medias."""
from collections import deque
from pathlib import Path
import math
import os
import re
import sys
import time

WINDOW = 0.005  # s de tiempo simulado
TOLERANCE = 0.01  # K (equivale a 0.01 °C de diferencia)
POLL = 2.0
SERIES = {'base': ('solid', 'baseSolid'), 'pared': ('fluid', 'interfaceFluid'),
          'fluido': ('fluid', 'volFluid')}
root = Path.cwd()
ready = Path(sys.argv[1])
solver_pid = int(sys.argv[2]) if len(sys.argv) > 2 else None
files = {}
values = {name: deque() for name in SERIES}

def paths():
    for name, (region, obj) in SERIES.items():
        for path in (root / 'postProcessing' / region / obj).glob('*/*.dat'):
            yield name, path

def log(msg):
    print(msg, flush=True)

def request_stop():
    p = root / 'system/controlDict'
    text = p.read_text()
    new, count = re.subn(r'(?m)^(\s*stopAt\s+)endTime(\s*;)', r'\1writeNow\2', text)
    if count != 1:
        raise RuntimeError('No se encontró exactamente una entrada stopAt endTime')
    tmp = p.with_name('.controlDict.estabilidad.tmp')
    tmp.write_text(new)
    os.chmod(tmp, p.stat().st_mode)
    os.replace(tmp, p)

# Ignorar completamente registros que ya existían antes de esta corrida.
for name, path in paths():
    try:
        st = path.stat()
        files[path] = (st.st_ino, st.st_size, '')
    except OSError:
        pass
ready.write_text('ready\n')
log('Monitor iniciado: ventana 5 ms, variación máxima < 0.01 K.')
while True:
    for name, path in paths():
        try:
            st = path.stat()
            inode, offset, partial = files.get(path, (st.st_ino, 0, ''))
            if inode != st.st_ino or st.st_size < offset:
                offset, partial = 0, ''
            with path.open() as f:
                f.seek(offset)
                text = partial + f.read()
                offset = f.tell()
            parts = text.split('\n')
            files[path] = (st.st_ino, offset, parts.pop())
            for line in parts:
                if not line.strip() or line.lstrip().startswith('#'):
                    continue
                cols = line.split()
                try:
                    t, temp = float(cols[0]), float(cols[1])
                except (ValueError, IndexError):
                    continue
                if not (math.isfinite(t) and math.isfinite(temp)):
                    continue
                q = values[name]
                if q and t <= q[-1][0]:
                    continue
                q.append((t, temp))
                while len(q) > 2 and q[1][0] <= t - WINDOW:
                    q.popleft()
        except OSError as exc:
            log(f'Aviso leyendo {path}: {exc}')
    if all(len(q) >= 2 and q[-1][0] - q[0][0] >= WINDOW for q in values.values()):
        latest = [q[-1][0] for q in values.values()]
        # Evita comparar series de distintas etapas si una deja de actualizarse.
        if max(latest) - min(latest) <= 0.0001:
            spans = {name: max(v for _, v in q) - min(v for _, v in q)
                     for name, q in values.items()}
            if all(span < TOLERANCE for span in spans.values()):
                log(f'Estabilidad en t≈{min(latest):.9g} s; variaciones K: {spans}. Solicitando escritura y parada.')
                request_stop()
                break
    time.sleep(POLL)
