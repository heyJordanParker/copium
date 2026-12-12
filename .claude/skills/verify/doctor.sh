#!/usr/bin/env bash
set -euo pipefail

port=${1:-}

credit=$(vastai show user --raw | python3 -c "import sys, json; print(json.load(sys.stdin)['credit'])")
instances=$(vastai show instances --raw | python3 -c "import sys, json; print(len(json.load(sys.stdin)))")
echo "vast credit: \$$credit"
echo "vast instances: $instances"

if [[ -n $port ]]; then
  header=$(curl -fsS "http://127.0.0.1:$port/" | grep -o '<span id="count">[0-9]*</span> of [0-9]* marked' | sed 's/<[^>]*>//g')
  echo "review page on $port: ${header:?no review page answers on port $port}"
fi
