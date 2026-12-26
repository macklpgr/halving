#!/bin/sh
# Repeats the checks and compares the output with expected.txt. Takes a few minutes.
#   sh check/all.sh
#   sh check/all.sh solve      also refutes the 58 formulas, needs CaDiCaL and about four hours
cd "$(dirname "$0")" || exit 1
output=$(mktemp)
for program in halving fractional chain families minimum minimum_controls; do
    echo "== $program.py"
    python3 -B $program.py || exit 1
done | tee "$output"
if ! diff expected.txt "$output"; then
    echo "DIFFERENT from expected.txt"
    exit 1
fi
rm "$output"
echo "All checks agree with expected.txt."
if [ "$1" = solve ]; then
    python3 -B minimum.py solve || exit 1
fi
