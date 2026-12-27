#!/bin/bash
# A failed test run that looks like a success, using nothing but the shell.
# Run: bash hidden_exit.sh
tests() { for n in 1 2 3; do echo "test $n ok"; done; echo "test 4 FAILED: total is 0"; for n in 5 6 7; do echo "test $n ok"; done; return 1; }

tests > /dev/null;               echo "tests alone            exit $?"
tests | tail -n 3 > /dev/null;   echo "tests | tail -n 3      exit $?"
tests > /dev/null || true;       echo "tests || true          exit $?"
set -o pipefail
tests | tail -n 3 > /dev/null;   echo "with pipefail          exit $?"
echo; echo "What the agent saw:"; tests | tail -n 3
exit 0
