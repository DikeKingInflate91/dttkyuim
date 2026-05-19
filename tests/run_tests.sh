#!/bin/bash
# Run all test programs and verify output
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
PASS=0
FAIL=0

run_test() {
    local src="$1"
    local name="$(basename "$src" .c)"
    local exe="$SCRIPT_DIR/$name"

    echo "--- Testing: $name ---"
    python3 -m compiler "$src" -o "$exe" 2>&1
    if [ $? -ne 0 ]; then
        echo "FAIL: $name (compilation failed)"
        FAIL=$((FAIL + 1))
        return
    fi

    "$exe" > "$SCRIPT_DIR/${name}.actual" 2>&1
    local exit_code=$?

    if [ -f "$SCRIPT_DIR/${name}.expected" ]; then
        if diff -q "$SCRIPT_DIR/${name}.expected" "$SCRIPT_DIR/${name}.actual" > /dev/null 2>&1; then
            echo "PASS: $name"
            PASS=$((PASS + 1))
        else
            echo "FAIL: $name (output mismatch)"
            diff "$SCRIPT_DIR/${name}.expected" "$SCRIPT_DIR/${name}.actual"
            FAIL=$((FAIL + 1))
        fi
    else
        echo "PASS: $name (compiled and ran, exit code $exit_code)"
        PASS=$((PASS + 1))
    fi

    rm -f "$exe" "$SCRIPT_DIR/${name}.actual"
}

cd "$REPO_DIR"

for src in "$SCRIPT_DIR"/*.c; do
    run_test "$src"
done

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ $FAIL -eq 0 ] || exit 1
