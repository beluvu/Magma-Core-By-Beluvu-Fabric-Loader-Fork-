#!/usr/bin/env bash
# Stage 8: checks the third-party mod results in the client log. A PASSED line is required for every
# expected mod, and crash signals in the log fail the check. Usage: tools/check-third-party.sh <client-log>
set -uo pipefail
LOG="${1:-client-test.log}"
status=0

for mod in "modmenu@7.2.2" "fabric-language-kotlin@1.10.20+kotlin.1.9.24"; do
	if grep -q "THIRD_PARTY: $mod PASSED" "$LOG"; then
		echo "PASSED $mod"
	else
		echo "FAILED $mod: no PASSED line in $LOG"
		status=1
	fi
done

if grep -q "THIRD_PARTY: FAILED" "$LOG"; then
	echo "FAILED: the probe reported failures:"
	grep "THIRD_PARTY: " "$LOG" | sed 's/^.*THIRD_PARTY/THIRD_PARTY/' | head -20
	status=1
fi

for signal in "NoClassDefFoundError" "Incompatible mods found" "Could not execute entrypoint"; do
	if grep -q "$signal" "$LOG"; then
		echo "FAILED: crash signal in log: $signal"
		status=1
	fi
done

exit $status
