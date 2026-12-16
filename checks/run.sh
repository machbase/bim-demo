#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source .cache/venv/bin/activate
node checks/rules.cjs
python -m checks.ifc
python -m checks.storage
python -m checks.sql
python -m checks.compatibility
python -m checks.clinic
python -m checks.energy
python -m checks.browser
