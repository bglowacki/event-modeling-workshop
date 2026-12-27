#!/usr/bin/env bash
# A model of tools for hire with six slips in it: planted.md says which.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p docs
python3 "$root/reference/model.py" page docs/event-model "$(dirname "${BASH_SOURCE[0]}")/hire.md" > /dev/null
