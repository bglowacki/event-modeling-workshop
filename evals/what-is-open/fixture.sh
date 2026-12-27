#!/usr/bin/env bash
# The board of the food delivery: three systems, some 9,000 tokens of models.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p docs
python3 "$root/reference/model.py" page docs/event-model "$root"/examples/order-demo/{order,restaurant,courier}.md > /dev/null
