#!/usr/bin/env bash
# Expand the bundled data in place so the pipeline scripts in code/ (which
# read uncompressed JSON) can run. Keeps the .gz originals. Expands to ~1.4 GB.
set -euo pipefail
cd "$(dirname "$0")/.."
count=0
while IFS= read -r -d '' f; do
  gunzip -kf "$f"
  count=$((count + 1))
done < <(find data -type f -name '*.json.gz' -print0)
echo "Decompressed ${count} file(s). The pipeline scripts in code/ can now run."
