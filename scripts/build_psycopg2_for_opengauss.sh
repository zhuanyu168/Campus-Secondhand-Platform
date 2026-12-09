#!/usr/bin/env bash
# Run from the project root on the openEuler course VM.
# Build against openGauss libpq, not the PostgreSQL libpq bundled by psycopg2-binary.
set -eu
export GAUSSHOME="${GAUSSHOME:-/opt/software/openGauss}"
export PATH="$GAUSSHOME/bin:$PATH"
export LD_LIBRARY_PATH="$GAUSSHOME/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
# Keep the host compiler on its matching C++ runtime.
if [ -f /usr/lib64/libstdc++.so.6 ]; then
    export LD_PRELOAD=/usr/lib64/libstdc++.so.6
fi
.venv/bin/python - <<'PY'
from pathlib import Path
import hashlib
path = Path('third_party/postgresql-9.2/libpq/libpq-fs.h')
expected = 'e7096e068e22f2300d259b8bbd8cf83de9120b14f8d4c9b8d11c6fa1e63e4a89'
if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
    raise SystemExit('Bundled PostgreSQL 9.2 header checksum differs.')
print('PostgreSQL 9.2 large-object flag header:', hashlib.sha256(path.read_bytes()).hexdigest())
PY
export CPATH="$PWD/third_party/postgresql-9.2:${OPENGAUSS_LIBPQ_INCLUDE:-/opt/software/openGauss-libpq-7.0.0/include}:$GAUSSHOME/include/postgresql"
# --no-cache-dir avoids accidentally reusing a wheel linked against PostgreSQL.
.venv/bin/pip install --no-cache-dir --no-binary=psycopg2 psycopg2==2.9.10
