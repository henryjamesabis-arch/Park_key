-- ParkKeys: roles and privileges (run as the OWNER / superuser, after 01 and 02)
-- CHANGE the three passwords below before using this anywhere real.

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'parkkeys_app') THEN
    CREATE ROLE parkkeys_app LOGIN PASSWORD 'CHANGE_ME_app';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'parkkeys_report') THEN
    CREATE ROLE parkkeys_report LOGIN PASSWORD 'CHANGE_ME_report';
  END IF;
END
$$;

-- nobody gets anything by default
REVOKE ALL ON ALL TABLES    IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- API role: only data changes (no CREATE / DROP / ALTER, cannot read the audit trail)
GRANT USAGE ON SCHEMA public TO parkkeys_app, parkkeys_report;
GRANT SELECT, INSERT, UPDATE, DELETE ON routes, users, queue, spots, otp, log, samples TO parkkeys_app;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO parkkeys_app;
GRANT EXECUTE ON FUNCTION fn_call_next(BIGINT), fn_avg_wait(BIGINT, INTEGER) TO parkkeys_app;

-- Report role: read-only, only through views (cannot see password hashes, e-mails or codes)
GRANT SELECT ON v_queue_live, v_route_summary, v_users_public TO parkkeys_report;
GRANT EXECUTE ON FUNCTION fn_avg_wait(BIGINT, INTEGER) TO parkkeys_report;

-- maintenance procedure: owner only (not granted to the API role)
REVOKE ALL ON PROCEDURE sp_cleanup_old_codes(INTEGER) FROM PUBLIC;
