#!/usr/bin/env bash
# Backup -> restore into a SEPARATE test database -> compare row counts. Proof that the backup works.
# Uses the standard PG* variables (PGHOST, PGPORT, PGUSER, PGPASSWORD). Example (Windows Git Bash / Linux / Mac):
#   PGUSER=postgres PGPASSWORD=... ./sql/restore_test.sh
set -euo pipefail
DB="${DB:-parkkeys}"; TEST="${TEST:-parkkeys_restore_test}"
mkdir -p backups
FILE="backups/parkkeys_$(date +%Y%m%d_%H%M%S).dump"
pg_dump --format=custom --no-owner --dbname="$DB" --file="$FILE"
echo "1) Backup written: $FILE ($(du -h "$FILE" | cut -f1))"
dropdb --if-exists "$TEST"; createdb "$TEST"
pg_restore --no-owner --dbname="$TEST" "$FILE"
echo "2) Restored into the test database: $TEST"
echo "3) Row counts (original vs restored):"
for t in routes users queue spots otp log samples audit_log; do
  a=$(psql -At -d "$DB" -c "SELECT count(*) FROM $t"); b=$(psql -At -d "$TEST" -c "SELECT count(*) FROM $t")
  printf '   %-10s %6s  %6s  %s\n' "$t" "$a" "$b" "$([ "$a" = "$b" ] && echo OK || echo MISMATCH)"
done
