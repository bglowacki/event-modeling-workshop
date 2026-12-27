#!/usr/bin/env bash
# The board of the parking permits, made by this copy of the plugin.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p docs
python3 "$root/reference/model.py" page docs/event-model "$root/site/permits.md" > /dev/null
