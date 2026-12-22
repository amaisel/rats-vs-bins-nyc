#!/bin/bash
# Usage: bash fetch.sh <raw dir>. Re-downloads the public NYC Open Data files (about 6 minutes).
# Prints FAIL <file> for any download that times out; rerun that line of jobs.txt.
JOBS="$(cd "$(dirname "$0")" && pwd)/jobs.txt"
mkdir -p "$1" && cd "$1" || exit 1
export B=https://data.cityofnewyork.us/resource
dl(){ curl -sfgG --retry 3 --max-time 280 "$B/$1.csv" --data-urlencode "\$query=$2" -o $3 || echo "FAIL $3"; }
export -f dl
xargs -P 8 -d '\n' -n1 bash -c < "$JOBS"
