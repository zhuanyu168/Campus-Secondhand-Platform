#!/usr/bin/env bash
# Explicit offline training or evaluation, on the handoff test database only.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence/handoff
case "$1" in
  train) files=(prepare train evaluate) ;;
  evaluate) files=(evaluate) ;;
  *) echo "Usage: bash scripts/price_demo.sh train|evaluate"; exit 2 ;;
esac
{
  for name in "${files[@]}"; do
    cat "sql/db4ai/$name.sql"
    echo
  done
} | sudo -iu omm gsql -d campus_secondhand_og_test -p 5432 -v ON_ERROR_STOP=1 \
  2>&1 | tee "evidence/handoff/local-price-$1.log"
