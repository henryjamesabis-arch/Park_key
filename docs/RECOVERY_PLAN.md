# Park Key — Backup, recovery and maintenance (IT 108)

## What is protected
All data is in PostgreSQL (`routes, users, queue, spots, otp, log, samples, audit_log`). The API holds no data of its own.

## Backups
| What | How | When |
|---|---|---|
| Logical dump (custom format) | `backend/sql/backup.sh` → `backups/parkkeys_<date>.dump` | before every demo/release and weekly |
| Provider backups | Neon keeps point-in-time history automatically (check the plan's retention) | continuous |
| Restore proof | `backend/sql/restore_test.sh` restores into `parkkeys_restore_test` and compares row counts | after each new schema version |

## Recovery steps
1. Stop the API (Render → Suspend) so nothing writes during the restore.
2. Create an empty database (or use the provider's restore).
3. `DATABASE_URL=<owner url> ./backend/sql/restore.sh backups/parkkeys_<date>.dump`
4. Run `backend/sql/03_security_roles.sql` again if roles are missing (roles are cluster-wide, not inside the dump).
5. Start the API, open `/health` (`database: up`), log in as admin, check the queue screen against `SELECT * FROM v_queue_live`.

Target: recovery in under 30 minutes; maximum data loss = changes since the last dump (provider point-in-time restore reduces this).

## Maintenance
| Task | Command | How often |
|---|---|---|
| Remove old e-mail codes | `CALL sp_cleanup_old_codes(24);` (owner role) | weekly |
| Refresh planner statistics | `VACUUM (ANALYZE);` | weekly |
| Review audit trail | `SELECT * FROM audit_log ORDER BY changed_at DESC LIMIT 50;` | before each demo |
| Change passwords of `parkkeys_app` / `parkkeys_report` | `ALTER ROLE ... PASSWORD '...'` | each semester |
| Retrain the wait-time model | Admin → Home → Retrain | after ~50 new finished trips |
