#!/bin/sh
# Runs the second set of programs and compares the output with expected.txt.
#   sh check/second/all.sh
cd "$(dirname "$0")" || exit 1
output=$(mktemp)
trap 'rm -f "$output"' EXIT
for program in points clusters formulas compare attack; do
    echo "== $program.py"
    python3 -B $program.py || { echo "$program.py FAILED"; break; }
done > "$output"
if ! diff expected.txt "$output"; then
    echo "DIFFERENT from expected.txt"
    exit 1
fi
cat "$output"
echo "All checks agree with second/expected.txt."
