# Park Key — Deployment (free tier)

Result: API on **Render** (https), database on **Neon** (PostgreSQL), web app on **GitHub Pages**, APK from GitHub Actions.

## 1. Database (Neon)
1. https://neon.tech → create a project, database `parkkeys`. Copy the **connection string** (it already contains `sslmode=require`).
2. In Neon's SQL editor run, in this order: `backend/sql/01_schema.sql`, `02_views_functions_triggers.sql`, `03_security_roles.sql`.
   (If you skip this, the API creates 01+02 itself on first start because the Neon default role is an owner.)
3. Optional but recommended for IT 108: `ALTER ROLE parkkeys_app PASSWORD '<strong>'` and use that role in `DATABASE_URL`.

## 2. API (Render)
1. Push the repo to GitHub (see `docs/APK_GUIDE.md` §0).
2. Render → New → **Blueprint** → pick the repo (it reads `render.yaml`).
3. Fill the variables: `DATABASE_URL`, `ADMIN_PASSWORD`, `ADMIN_EMAIL`, `SMTP_USER`, `SMTP_PASS` (Gmail App Password). `SECRET_KEY` is generated.
   Keep `DEMO_MODE=false`.
4. When it is live, open `https://<your-service>.onrender.com/health` → `{"status":"ok","database":"up",...}` and `/docs`.
5. Free services sleep after ~15 min idle: **open `/health` a minute before your demo.**

## 3. Web app (GitHub Pages)
1. GitHub repo → Settings → Pages → Source: **GitHub Actions**.
2. Settings → Secrets and variables → Actions → **Variables** → New: `API_URL` = `https://<your-service>.onrender.com`
3. Actions → *Deploy web to GitHub Pages* → Run workflow. The site is at `https://<user>.github.io/<repo>/`.

## 4. Check
`python backend/tools/smoke_test.py https://<your-service>.onrender.com` needs `DEMO_MODE=true`, so run it against a local server, not production.
For production, check manually with the table in `docs/TESTING.md`.
