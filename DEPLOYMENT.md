# GitPulse Deployment Guide

## 1. Database (Supabase)

1. Create a new Supabase project.
2. Open the **SQL Editor** and execute `supabase/migrations/0001_initial_schema.sql`.
3. Verify in **Database → Replication** that `activity_events`, `notifications`, and `sync_status` are enabled for `supabase_realtime`.
4. Copy the **Transaction/Session Pooler** PostgreSQL connection string for `DATABASE_URL` (format: `postgresql+psycopg://postgres.[ref]:[password]@aws-0-[region].pooler.supabase.com:5432/postgres?sslmode=require`).

---

## 2. Backend (Render / Railway / Fly.io)

1. Create a new **Web Service** pointing to `backend/`.
2. **Build Command**: `pip install -r requirements.txt`
3. **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. **Environment Variables**:
   - `ENVIRONMENT=production`
   - `BACKEND_URL=https://api.yourdomain.com`
   - `FRONTEND_URL=https://app.yourdomain.com`
   - `DATABASE_URL=<supabase-postgresql-url>`
   - `SESSION_SECRET=<64-char-random-secret>`
   - `ENCRYPTION_KEY=<fernet-key>`
   - `GITHUB_APP_ID=<app-id>`
   - `GITHUB_APP_SLUG=<app-slug>`
   - `GITHUB_CLIENT_ID=<client-id>`
   - `GITHUB_CLIENT_SECRET=<client-secret>`
   - `GITHUB_PRIVATE_KEY=<pem-with-\n-newlines>`
   - `GITHUB_WEBHOOK_SECRET=<webhook-secret>`

---

## 3. Frontend (Vercel)

1. Import the repository in Vercel and set **Root Directory** to `frontend`.
2. **Framework Preset**: Vite
3. **Build Command**: `npm run build`
4. **Output Directory**: `dist`
5. **Environment Variables**:
   - `VITE_API_URL=https://api.yourdomain.com`
   - `VITE_SUPABASE_URL=https://<project>.supabase.co`
   - `VITE_SUPABASE_ANON_KEY=<supabase-anon-key>`

---

## 4. Update GitHub App URLs

After deploying:
- Set **Callback URL** to `https://api.yourdomain.com/api/auth/github/callback`
- Set **Webhook URL** to `https://api.yourdomain.com/api/webhooks/github`
- Verify webhook deliveries return `200 OK` in GitHub App **Advanced → Recent Deliveries**.
