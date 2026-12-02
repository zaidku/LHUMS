# Deploy on Vercel

The UMS runs on Vercel as one serverless Flask app (`api/index.py`, routed by `vercel.json`).
The tables are created by the app on its first start. Nothing else to run.

1. Vercel → **Add New → Project** → import `zaidku/LHUMS`. Keep the defaults.
2. In the project: **Storage → Create → Neon (Postgres)** → connect it. Vercel adds `DATABASE_URL` for you.
3. **Settings → Environment Variables**, add:
   - `SECRET_KEY`: any long random text
   - `JWT_SECRET_KEY`: any long random text (use the same value in the Case Service)
4. **Deploy.** Check `https://<your-project>.vercel.app/api/health`.

Optional:
- `REDIS_URL`: a hosted Redis (Vercel Storage → Upstash). Without it, rate limits and cache are per instance.
- `CORS_ORIGINS`: which sites may call it from the browser (default: crownflow.app, bench.linkstechnologies.io).
- Mail (`MAIL_SERVER`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER`) for password reset emails.
