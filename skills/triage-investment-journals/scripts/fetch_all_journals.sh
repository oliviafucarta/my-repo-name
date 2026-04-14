#!/bin/bash
# Usage: ./fetch_all_journals.sh <fund-uuid> <output-dir>
set -e
FUND_UUID=$1
DIR=$2
if [ -z "$FUND_UUID" ] || [ -z "$DIR" ]; then
  echo "Usage: ./fetch_all_journals.sh <fund-uuid> <output-dir>"
  exit 1
fi
mkdir -p "$DIR"
PAGE=1
while true; do
  OUTPUT="$DIR/journals_p${PAGE}.json"
  carta fa list triage-journal "$FUND_UUID" --page "$PAGE" > "$OUTPUT"
  RESULTS=$(python3 -c "import json; d=json.load(open('$OUTPUT')); print(f'results={len(d[\"results\"])} has_next={d[\"has_next\"]} num_pages={d[\"num_pages\"]}')")
  echo "Page $PAGE: $RESULTS"
  HAS_NEXT=$(python3 -c "import json; print(json.load(open('$OUTPUT'))['has_next'])")
  [ "$HAS_NEXT" = "False" ] && break
  PAGE=$((PAGE + 1))
done
echo "Done: $PAGE page(s) saved to $DIR"
