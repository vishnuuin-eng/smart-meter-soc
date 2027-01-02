#!/bin/bash
set -e; cd "$(dirname "$0")"
grep -q "356" REPORT.md; grep -q "0.54" REPORT.md; grep -q "601/636" REPORT.md
grep -q "production HOLD" REPORT.md; grep -q "0 fully qualified" REPORT.md
grep -q "2726.1, 1230.0" candidate/config173.yaml
grep -q "0.85, 0.65" candidate/config173c.yaml
test -f mission173_reroute.png; test -f collision173_grt.json
echo "PROBE173 PASS"
