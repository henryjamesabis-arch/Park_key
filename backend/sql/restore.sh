#!/usr/bin/env bash
# ParkKeys restore:  DATABASE_URL=postgresql://... ./sql/restore.sh backups/parkkeys_XXXX.dump
# Restores into the database in DATABASE_URL (it replaces the objects inside it). Stop the API first.
set -euo pipefail
: "${DATABASE_URL:?Set DATABASE_URL first}"
file="${1:?Give the .dump file}"
pg_restore --clean --if-exists --no-owner --dbname="$DATABASE_URL" "$file"
echo "Restored from $file"
