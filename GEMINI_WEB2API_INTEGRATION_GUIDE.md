# Zero Noise Cricket v2.0 × `gemini-web2api-go` Implementation Guide (₹0 / No Credit Card)

This step-by-step guide shows how to integrate [`zexadev/gemini-web2api-go`](https://github.com/zexadev/gemini-web2api-go) into your **Zero Noise Cricket v2.0** autonomous media desk while keeping your entire stack strictly **₹0/month** and **zero credit/debit card required**.

## Architecture Overview

Zero Noise Cricket v2.0 runs on ephemeral GitHub Actions runners in a **public repository**, whereas `gemini-web2api-go` is a stateful Go proxy that stores rotating Google web session cookies (`__Secure-1PSID`, `__Secure-1PSIDTS`, `SAPISID`).

To avoid losing cookies between 6-minute GitHub Actions runs—and to ensure session databases are never accidentally committed to your public repo—host `gemini-web2api-go` externally and connect it to `core/key_pool.py` as an OpenAI-compatible provider.

| Component | Recommended ₹0 / No-Card Tool | Role in Upgraded Stack |
| :--- | :--- | :--- |
| **Proxy Host** | [Render Free Web Service (Docker)](https://render.com/hosting/docker) | Runs `ghcr.io/zexadev/gemini-web2api-go` with HTTPS (`*.onrender.com`), 750 free hours/month, no card required. |
| **Persistent Database** | [Neon Free PostgreSQL](https://neon.com/pricing) | Permanent free Postgres (1 GB storage, 100 CU-hrs/mo, no card required) via `SQL_DSN` so cookies survive Render restarts. |
| **Keep-Alive Ping** | Existing `cloudflare_worker/worker.js` | Sends a lightweight `GET /` ping every 10 minutes so Render never hits its 15-minute idle sleep. |
| **Cookie Sync** | Built-in `extension/` (Chrome/Edge/Firefox) | Automatically pushes refreshed Google cookies to `POST /admin/api/cookies/sync`. |
| **Fallback Router** | Existing `core/key_pool.py` | Routes Editorial, Auditor, and Vision QA calls to `gemini-web2api-go` with automatic failover to your 5 existing free APIs. |

> **Why not Render's built-in Free Postgres?** Render's free PostgreSQL database expires after 30 days. Pairing Render Free Docker with **Neon Free PostgreSQL** avoids any 30-day expiry and still requires no credit card.

---

## Step 1: Create a Permanent Free Database on Neon (No Card)

1. Sign up at [neon.com](https://neon.com/pricing) using GitHub or Google (no credit card required).
2. Create a new project (e.g., `znc-gemini-proxy`) on the **Free** plan.
3. Copy the PostgreSQL connection string from the dashboard. It looks like:
   ```text
   postgres://<user>:<password>@<ep-host>.neon.tech/neondb?sslmode=require
   ```
4. Keep this string handy—`gemini-web2api-go` automatically creates all required tables on first boot when `SQL_DSN` is set.

---

## Step 2: Deploy `gemini-web2api-go` on Render Free Tier (No Card)

1. Sign up at [render.com](https://render.com/) using GitHub (no credit card required).
2. Click **New → Web Service** and choose **Deploy an existing image from a registry**.
3. Enter the official container image URL:
   ```text
   ghcr.io/zexadev/gemini-web2api-go:latest
   ```
   *(Optional: pin a specific release tag such as `ghcr.io/zexadev/gemini-web2api-go:v4.37.0` from the repository's Releases page for stability.)*
4. Select the **Free** instance type (512 MB RAM, 750 free hours/month).
5. Under **Environment Variables**, add the following keys:

| Variable | Example Value | Purpose |
| :--- | :--- | :--- |
| `PORT` | `8083` | Tells Render which port `gemini-web2api-go` listens on (`--port 8083`). |
| `ADMIN_TOKEN` | `<strong-random-32-char-secret>` | Secures the `/admin` dashboard and `/admin/api/*` endpoints. |
| `API_KEY` | `sk-gemini-<strong-random-token>` | Locks the OpenAI-compatible API key so it cannot be changed at runtime. |
| `SQL_DSN` | `postgres://...neon.tech/neondb?sslmode=require` | Persists accounts, cookies, and settings in Neon PostgreSQL. |

6. Click **Create Web Service** and wait for the deployment to go live. Note your permanent HTTPS URL:
   ```text
   https://<your-service-name>.onrender.com
   ```
7. Verify the health endpoint by opening `https://<your-service-name>.onrender.com/` in your browser.

---

## Step 3: Load Google Accounts & Enable Auto Cookie Sync

1. Open `https://<your-service-name>.onrender.com/admin` and sign in with your `ADMIN_TOKEN`.
2. **Use dedicated Google accounts** (avoid your primary personal Google account, as reverse-proxying web sessions can carry account or Terms of Service risks).
3. Install the official browser extension from the `extension/` folder of [`zexadev/gemini-web2api-go`](https://github.com/zexadev/gemini-web2api-go) (supports Chrome, Edge, and Firefox).
4. Configure the extension with:
   - **Server URL:** `https://<your-service-name>.onrender.com`
   - **Admin Token:** your `ADMIN_TOKEN`
5. Whenever you open your browser, the extension automatically syncs fresh cookies (`SAPISID`, `__Secure-1PSID`, `__Secure-1PSIDTS`) to `POST /admin/api/cookies/sync` and re-enables accounts if cookies rotate.
6. In the admin panel settings:
   - Enable `temporary_chat` or `auto_delete_conversation` if you only want text and Vision QA (keeps account chat history clean).
   - Keep both **disabled** if you plan to test `/v1/videos/{id}/extend` for Reels B-roll.

---

## Step 4: Keep Render Awake 24/7 Using Your Existing Cloudflare Worker

Render's free web service spins down after 15 minutes of inactivity. Since your `cloudflare_worker/worker.js` already wakes up every **2 minutes** on Cloudflare's free edge cron, add a lightweight keep-alive ping every 10 minutes inside your scheduled handler:

```javascript
// Inside cloudflare_worker/worker.js scheduled() handler
const minute = new Date().getUTCMinutes();
if (minute % 10 === 0 && env.GEMINI_WEB_HEALTH_URL) {
  ctx.waitUntil(
    fetch(env.GEMINI_WEB_HEALTH_URL, { method: "GET" }).catch(() => {})
  );
}
```

Add `GEMINI_WEB_HEALTH_URL` (`https://<your-service-name>.onrender.com/`) as a secret/variable in your Cloudflare Worker settings. One service running continuously uses ~730–744 hours/month, which stays inside Render's 750 free hours/month workspace quota.

---

## Step 5: Add Secrets to Your Public GitHub Repository

Never store proxy credentials, `SQL_DSN`, or cookie files inside `state/` or anywhere in your public repository.

1. Go to your GitHub repo **Settings → Secrets and variables → Actions → New repository secret**.
2. Add two secrets:
   - `GEMINI_WEB_BASE_URL`: `https://<your-service-name>.onrender.com/v1`
   - `GEMINI_WEB_API_KEY`: `sk-gemini-<your-random-token>`
3. Expose them in `.github/workflows/znc_v2_company.yml` under the job's `env:` block:

```yaml
env:
  GEMINI_WEB_BASE_URL: ${{ secrets.GEMINI_WEB_BASE_URL }}
  GEMINI_WEB_API_KEY: ${{ secrets.GEMINI_WEB_API_KEY }}
```

4. Add safety entries to `.gitignore` so local testing artifacts never leak into Git:

```gitignore
*.db
*.sqlite
cookies*.json
```

---

## Step 6: Wire `gemini-web2api-go` into `core/key_pool.py`

Because `gemini-web2api-go` implements OpenAI's `/v1/chat/completions` format, it plugs directly into your existing provider rotation logic alongside Inferway, Malibu, Groq, and OpenRouter.

### Recommended Provider Order

| Priority | Provider | Chains | Rationale |
| :---: | :--- | :--- | :--- |
| **1** | `GEMINI_API_KEYS` (Google AI Studio) | Editorial, Auditor, Vision QA | Official API, lowest latency, reliable native JSON mode for 6-min `breaking_news`. |
| **2** | **`GEMINI_WEB_API_KEY` (`gemini-web2api-go`)** | Editorial, Auditor, Vision QA | High-quality Gemini web models (Gemini 4 Hydrogen / Neon / Carbon) with automatic failover. |
| **3** | `INFERWAY_API_KEYS` | Editorial, Auditor, Vision QA | 1.5M free tokens/day fallback. |
| **4** | `MALIBU_API_KEYS` | Editorial, Auditor | 1M free tokens/day fallback. |
| **5** | `GROQ_API_KEYS` | Editorial, Auditor | Ultra-low-latency text fallback. |
| **6** | `OPENROUTER_API_KEYS` | Editorial, Auditor, Vision QA | Final safety net. |

### Key Implementation Rules for `core/key_pool.py`

1. **Skip `response_format` upfront:** Web-proxied Gemini does not guarantee strict OpenAI `response_format` schema enforcement. Send JSON instructions in the system prompt and skip `response_format` for this provider.
2. **Strip Markdown fences before Pydantic v2 validation (`schemas.py`):** Web responses occasionally wrap JSON in ```` ```json ... ``` ```` blocks. Strip leading/trailing fences before calling `Model.model_validate_json(...)`.
3. **Use tight timeouts to protect `znc-v2-company-runner`:** Set `timeout=30` seconds for text calls and `timeout=45` seconds for Vision QA so a sleeping container or expired cookie fails over immediately instead of stalling the repo-wide concurrency lock.
4. **Cooldown handling:** Treat HTTP `401`, `403`, `429`, and `503` from `gemini-web2api-go` by placing it on cooldown (35s for `429`, 25s for `5xx`, or skipping for the rest of the run on `401`/`403`) and immediately rotating to Inferway/Groq/OpenRouter.

### Example OpenAI-Compatible Call Pattern (Python)

```python
import os
from openai import OpenAI

def get_gemini_web_client():
    base_url = os.getenv("GEMINI_WEB_BASE_URL")
    api_key = os.getenv("GEMINI_WEB_API_KEY")
    if not base_url or not api_key:
        return None
    return OpenAI(base_url=base_url, api_key=api_key, timeout=30.0)
```

---

## Step 7: Vision QA & Optional Video Upgrades

### Vision QA (`departments/visual_qa/gatekeeper.py`)
Your gatekeeper already compresses rendered 1080×1350 cards to 720px JPEG. Pass that JPEG as a base64 data URL (`data:image/jpeg;base64,...`) in the `image_url` field of `/v1/chat/completions`. `gemini-web2api-go` accepts up to 10 base64 attachments (50 MiB max per request).

### Breaking News Photos (`media_scout.py`) — Do Not Replace
Keep your existing `media_scout.py` + `rembg` + Playwright pipeline for breaking news cards. Real cricket journalism requires authentic match photos rather than AI-generated player imagery.

### Reels & Hype Drafts (`Dept 3` & `Dept 4`) — Optional Video B-Roll
Because `Dept 3` (Reels Studio) and `Dept 4` (Hype Studio) are strictly `[DRAFT — NOT PUBLISHED]` Telegram previews, they are safe places to experiment with `POST /v1/videos`:
- Pass `aspect_ratio: "9:16"` (or `size: "720x1280"`) for vertical Reels.
- Handle HTTP `429` (`video_quota_exhausted`) and `video_refused` by falling back cleanly to your existing Remotion/FFmpeg pipeline.

---

## Step 8: Alternative No-Card Hosting (If Google Flags Datacenter IPs)

If Google frequently invalidates cookies from Render's datacenter IP, switch to one of these zero-card alternatives:

- **Home PC / Laptop / Old Android (Termux) + Cloudflare Quick Tunnel:**
  1. Download the prebuilt `gemini-web2api-go` binary from GitHub Releases and run:
     ```bash
     ./gemini-web2api-go_* --port 8083 --admin-token <ADMIN_TOKEN>
     ```
  2. Expose it with a free Cloudflare Quick Tunnel (no account or card required):
     ```bash
     cloudflared tunnel --url http://127.0.0.1:8083
     ```
  3. Update `GEMINI_WEB_BASE_URL` in GitHub Secrets with the generated `https://<random>.trycloudflare.com/v1` URL. *(Note: Quick Tunnel URLs change when `cloudflared` restarts; use local SQLite with zero external DB needed.)*
- **GitHub Actions Sidecar + Neon PostgreSQL (Zero External Host):**
  Download the ~19 MB `gemini-web2api-go_*_linux_amd64` binary inside `.github/workflows/znc_v2_company.yml`, start it on `127.0.0.1:8083` with `SQL_DSN` pointing to Neon, and run `run_company.py`. Tradeoff: no live browser-extension sync and higher chance of datacenter IP cookie drops.

---

## Step 9: Verification Checklist

1. **Direct API smoke test:**
   ```bash
   curl https://<your-service-name>.onrender.com/v1/chat/completions \
     -H "Authorization: Bearer sk-gemini-<your-token>" \
     -H "Content-Type: application/json" \
     -d '{"model":"gemini-3.6-flash","messages":[{"role":"user","content":"Reply with OK"}]}'
   ```
2. **Trigger a safe manual job from Telegram:** Send `/trends` or `/news` to your Telegram bot and check the GitHub Actions run logs to confirm `core/key_pool.py` connects cleanly and falls back gracefully if you temporarily set an invalid model.
3. **Check quota visibility:** Call `GET /admin/api/quota` with your `ADMIN_TOKEN` (optionally once during your Thursday/Sunday `weekly_board` audit) to monitor remaining 5-hour and weekly web quota buckets.
4. **Audit your public repo:** Run `git status` and inspect your latest commit on GitHub to confirm no `.db`, cookie JSON, or API tokens were committed to `state/` or `docs/`.
