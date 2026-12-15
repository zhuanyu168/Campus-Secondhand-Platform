#!/usr/bin/env bash
# From project root, as the ordinary VM user.
set -euo pipefail
cd "$(dirname "$0")/.."
export GAUSSHOME=/opt/software/openGauss
export MIGRATION_CONFIG="$PWD/.private/target.local.json"
export CAMPUS_TEST_CONFIG="$MIGRATION_CONFIG"
export CAMPUS_DB_CONFIG="$MIGRATION_CONFIG"
mkdir -p evidence/handoff
py=.venv/bin/python
"$py" scripts/verify_handoff_snapshot.py --report evidence/handoff/local-before.json
status=0
LD_PRELOAD=/usr/lib64/libstdc++.so.6 LD_LIBRARY_PATH="$GAUSSHOME/lib" \
  "$py" -m pytest -vs --tb=short tests/api tests/test_verification_fixes.py tests/test_campus_regression.py \
  --junitxml=evidence/handoff/local-regression.xml 2>&1 | tee evidence/handoff/local-regression.log || status=$?
"$py" scripts/verify_handoff_snapshot.py --report evidence/handoff/local-after.json
exit "$status"
