# Park Key — New repo + Android APK (step by step)

## 0. Put the project in your new GitHub repo (`henryjamesabis-arch/Park_key`)
Do this from the folder that contains `backend/`, `frontend/`, `docs/`. **Check first** that `backend/.env` does not exist inside it
(real secrets never go to a public repo) and that `git status` does not list any `.env`.

```powershell
git init
git branch -M main
git remote add origin https://github.com/henryjamesabis-arch/Park_key.git
# several real commits (the panel looks at the history):
git add backend/app backend/requirements.txt backend/requirements-dev.txt backend/.env.example backend/Dockerfile backend/.dockerignore .gitignore
git commit -m "Backend: FastAPI app with auth, roles, queue, admin and ML wait-time model"
git add backend/sql
git commit -m "Database: schema, views, triggers, roles, transactions, EXPLAIN demo, backup scripts"
git add backend/tests backend/tools backend/pytest.ini
git commit -m "Tests: pytest suite and live smoke test"
git add frontend
git commit -m "Frontend: Flutter app (web + Android) connected to the FastAPI backend"
git add .github render.yaml
git commit -m "CI, GitHub Pages deploy, APK build and Render blueprint"
git add docs README.md
git commit -m "Docs: database, testing, deployment, recovery plan, methodology, requirements map"
git push -u origin main
```
From now on commit small and often (one feature or fix per commit). Do not rewrite or reset history.

## 1. The APK needs a public HTTPS API
A phone cannot reach `127.0.0.1` on your PC. First finish `docs/DEPLOYMENT.md` §1–2 so you have
`https://<your-service>.onrender.com`. Test it in the phone's browser: `/health` must show `"status":"ok"`.

## 2. Build the APK on GitHub (no Android Studio needed)
1. GitHub repo → Settings → Secrets and variables → Actions → **Variables** → New repository variable:
   name `API_URL`, value `https://<your-service>.onrender.com` (no trailing slash).
2. Actions tab → **Build Android APK** → *Run workflow* (you can also type the URL there).
3. Wait ~8–10 minutes. Open the finished run → **Artifacts** → download `park-keys-apk` → unzip → `app-release.apk`.

## 3. Install on the phone
1. Send `app-release.apk` to the phone (Drive, USB, Messenger).
2. Open it → Android asks to allow "install unknown apps" for that app → allow → Install.
3. Open **Park Keys**. First login after the server slept can take up to a minute: open `/health` in the browser first.

## 4. Build it yourself instead (optional)
```powershell
cd frontend
flutter create . --platforms=android --org com.parkkeys --project-name park_keys
# add <uses-permission android:name="android.permission.INTERNET"/> to android/app/src/main/AndroidManifest.xml
flutter pub get
flutter build apk --release --dart-define=API_URL=https://<your-service>.onrender.com
# result: build/app/outputs/flutter-apk/app-release.apk
```

## Troubleshooting
| Problem | Fix |
|---|---|
| "Cannot reach the server" | wrong/missing `API_URL`, API asleep, or the phone has no internet. Open `<API_URL>/health` in the phone browser |
| Workflow error "No API URL" | add the `API_URL` variable (step 2.1) |
| Workflow error "must start with https://" | use the Render https URL |
| No code e-mail arrives | set `SMTP_USER` / `SMTP_PASS` (Gmail App Password) on Render; otherwise codes only appear in Render's log |
| Changed the API URL | re-run the workflow: the URL is baked into the APK at build time |
