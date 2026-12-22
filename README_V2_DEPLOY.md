# Zero Noise Cricket v2.0 — Complete Fresh Deploy Guide (₹0/month)

## 1. Fresh Public GitHub Repository (Unlimited Free Actions + Live Media Kit)
1. Delete all old v4 files from your public GitHub repo (or start a fresh public repo) and upload the contents of `zero_noise_v2/` to the root.
2. Go to **Settings → Secrets and variables → Actions** and add:
   - `GEMINI_API_KEYS`: comma-separated keys from 2–3 free Google AI Studio accounts (`key1,key2,key3`)
   - `GEMINI_WEB_BASE_URL`: *(optional, ₹0 no-card)* HTTPS URL of your `zexadev/gemini-web2api-go` instance (e.g. `https://<your-service>.onrender.com/v1`)
   - `GEMINI_WEB_API_KEYS`: *(optional, ₹0 no-card)* `sk-gemini-...` key from your `gemini-web2api-go` instance
   - `GROQ_API_KEYS`: comma-separated free Groq keys (`key1,key2`)
   - `INFERWAY_API_KEYS`: comma-separated free Inferway keys
   - `MALIBU_API_KEYS`: comma-separated free Malibu keys
   - `OPENROUTER_API_KEYS`: comma-separated free OpenRouter keys (`key1,key2`)
   - `CEREBRAS_API_KEYS`: *(optional)* free Cerebras key
   - `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
   - `META_ACCESS_TOKEN`, `IG_BUSINESS_ID`, `FB_PAGE_ID`
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
   - *(Optional Actions Variables)* `GEMINI_WEB_MODEL` / `GEMINI_WEB_VISION_MODEL` (defaults to `gemini-3.6-flash`)
3. **Enable your Free Auto-Updating Media Kit:** Go to **Settings → Pages → Build and deployment → Branch: `main` / `/docs`**. Every Sunday at 9:00 PM IST, your Monetization Desk refreshes `docs/index.html` with live followers, reach, engagement rate, and dynamic INR rates.

## 2. Deploy the Free Cloudflare Worker (Replaces n8n — Never Sleeps)
1. Create a free Worker at https://dash.cloudflare.com named `zero-noise-cricket-v2`, paste `cloudflare_worker/worker.js`, and deploy.
2. Under **Settings → Triggers → Cron Triggers**, add `*/2 * * * *`.
3. Under **Settings → Variables and Secrets**, add:
   - `GITHUB_REPO` (e.g. `phillipajohnson35-coder/zero-noise-cricket-worker`)
   - `GITHUB_PAT` (Fine-grained token with `Contents: Read/Write` + `Actions: Read/Write`)
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `GEMINI_WEB_HEALTH_URL` *(optional)*: `https://<your-service>.onrender.com/` to keep Render's free Docker instance awake 24/7
4. Set your Telegram Bot webhook once in your browser:
   `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=https://<your-worker>.workers.dev`

## 3. Optional `gemini-web2api-go` Setup (₹0 / No Credit Card)
See `GEMINI_WEB2API_INTEGRATION_GUIDE.md` in this repo for the complete step-by-step setup on Render Free Docker + Neon Free PostgreSQL (or a home machine + Cloudflare Quick Tunnel) with zero credit card required.

## 4. Telegram Commands Available Anytime
- `/target followers=5000 reach=500000` — Sets weekly/monthly targets for the CEO Agent & Data Analyst
- `/learn <note>` (attach any photo, cover image, or video up to 20.5 MB) — Updates versioned `design_playbook.json`
- `/news` • `/carousel` • `/reel` • `/evergreen` • `/hype` • `/sniper` • `/trends` • `/audit` • `/brands` • `/status`
