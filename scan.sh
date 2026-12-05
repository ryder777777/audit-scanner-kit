#!/bin/bash
# audit-pipeline/scan.sh <file.sol | dir> — run slither, draft the report.
set -u
export PATH="$HOME/.local/bin:$PATH"
HERE="$(cd "$(dirname "$0")" && pwd)"
TARGET="${1:-$HERE/VulnerableBank.sol}"
slither "$TARGET" --json /tmp/slither-out.json > /tmp/slither-err.txt 2>&1
echo "slither-exit: $? (0 = clean, 1 = findings, 255 = compile error)"
tail -3 /tmp/slither-err.txt
python3 "$HERE/report.py" /tmp/slither-out.json
