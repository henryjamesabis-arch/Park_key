#!/usr/bin/env bash
# ParkKeys backup:  DATABASE_URL=postgresql://... ./sql/backup.sh [folder]
set -euo pipefail
: "${DATABASE_URL:?Set DATABASE_URL first}"
dir="${1:-backups}"; mkdir -p "$dir"
file="$dir/parkkeys_$(date +%Y%m%d_%H%M%S).dump"
pg_dump --format=custom --no-owner --dbname="$DATABASE_URL" --file="$file"
echo "Backup written: $file ($(du -h "$file" | cut -f1))"
