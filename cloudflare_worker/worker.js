/**
 * Zero Noise Cricket v2.0 — Complete Cloudflare Worker (All 7 Departments, ₹0/month, Never Sleeps)
 * Schedules (UTC -> IST = UTC+5:30):
 *   - Every 2 min                        : breaking_news (dispatched every 6 min)
 *   - Every 10 min                       : optional gemini-web2api-go keep-alive ping (Render free tier)
 *   - Every 20 min                       : community_replies (official Graph API)
 *   - Every 3 hours                      : trend_radar
 *   - 03:30 UTC (9:00 AM IST) Mon-Sat    : daily_reel (Live Explainer)
 *   - 03:30 UTC (9:00 AM IST) Sun        : evergreen_reel (Evergreen Cricket History)
 *   - 07:30 UTC (1:00 PM IST) Daily      : daily_carousel
 *   - 12:30 UTC (6:00 PM IST) Tue/Thu/Sat: hype_edit (Velocity / Beat-Sync / Podcast)
 *   - 07:00 & 15:00 UTC (12:30 & 8:30 PM): external_sniper (In-Niche + Out-of-Niche Memes)
 *   - 14:30 UTC Thu (8:00 PM IST)        : midweek_pulse (Data Analyst -> CEO + Founder)
 *   - 15:30 UTC Sun (9:00 PM IST)        : weekly_board (Analyst -> CEO -> Media Kit + Brand Desk)
 * Telegram Commands: /target, /learn (photo/video/animation/doc), /news, /carousel, /reel, /evergreen, /hype, /sniper, /trends, /audit, /brands, /status
 */

async function dispatchGitHub(env, eventType, clientPayload = {}) {
  const url = `https://api.github.com/repos/${env.GITHUB_REPO}/dispatches`;
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_PAT}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "ZeroNoiseCricketV2-Worker",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ event_type: eventType, client_payload: clientPayload }),
  });
  return resp.status;
}

async function replyTelegram(env, chatId, text) {
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, text }),
  });
}

function extractTelegramFileId(msg) {
  if (msg.photo && msg.photo.length) return msg.photo[msg.photo.length - 1].file_id;
  if (msg.video && msg.video.file_id) return msg.video.file_id;
  if (msg.animation && msg.animation.file_id) return msg.animation.file_id;
  if (msg.document && msg.document.file_id) return msg.document.file_id;
  return "";
}

export default {
  async scheduled(controller, env, ctx) {
    const now = new Date();
    const d = now.getUTCDay(); // 0=Sun, 2=Tue, 4=Thu, 6=Sat
    const h = now.getUTCHours();
    const m = now.getUTCMinutes();

    ctx.waitUntil(
      (async () => {
        if (m % 10 === 0 && env.GEMINI_WEB_HEALTH_URL) {
          await fetch(env.GEMINI_WEB_HEALTH_URL, { method: "GET" }).catch(() => {});
        }

        if (m % 6 === 0) await dispatchGitHub(env, "breaking_news", { trigger: "cron_6m" });

        if (m % 20 === 0) await dispatchGitHub(env, "community_replies", { trigger: "cron_20m" });
        if (m === 0 && h % 3 === 0) await dispatchGitHub(env, "trend_radar", { trigger: "cron_3h" });
        if (h === 3 && m === 30) {
          await dispatchGitHub(env, d === 0 ? "evergreen_reel" : "daily_reel", { trigger: "9am_ist" });
        }
        if (h === 6 && m === 30) {
          await dispatchGitHub(env, "daily_reel", { trigger: "12pm_ist" });
        }
        if (h === 7 && m === 30) await dispatchGitHub(env, "daily_carousel", { trigger: "1pm_ist" });
        if (h === 12 && m === 30 && (d === 2 || d === 4 || d === 6)) {
          await dispatchGitHub(env, "hype_edit", { trigger: "6pm_ist" });
        }
        if ((h === 7 || h === 15) && m === 0) await dispatchGitHub(env, "external_sniper", { trigger: "sniper_ist" });
        if (d === 4 && h === 14 && m === 30) await dispatchGitHub(env, "midweek_pulse", { trigger: "thu_8pm_ist" });
        if (d === 0 && h === 15 && m === 30) await dispatchGitHub(env, "weekly_board", { trigger: "sun_9pm_ist" });
      })()
    );
  },

  async fetch(request, env, ctx) {
    if (request.method !== "POST") return new Response("Zero Noise Cricket v2.0 Worker Online", { status: 200 });
    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("Bad JSON", { status: 400 });
    }

    const msg = update.message || update.edited_message;
    if (!msg || !msg.chat) return new Response("OK", { status: 200 });

    const chatId = String(msg.chat.id);
    if (env.TELEGRAM_CHAT_ID && chatId !== String(env.TELEGRAM_CHAT_ID)) {
      return new Response("Unauthorized", { status: 200 });
    }

    const text = (msg.text || msg.caption || "").trim();
    const commands = {
      "/news": ["breaking_news", "⚡ Triggered Breaking News Scout + Visual QA."],
      "/carousel": ["daily_carousel", "🎠 Triggered Daily Carousel Studio."],
      "/reel": ["daily_reel", "🎬 Triggered Remotion Live Explainer Reel Studio."],
      "/evergreen": ["evergreen_reel", "🏛️ Triggered Evergreen Cricket History Reel Studio."],
      "/hype": ["hype_edit", "🔥 Triggered Velocity Beat-Sync Hype & Podcast Studio."],
      "/sniper": ["external_sniper", "🎯 Triggered External Engagement Sniper (In-Niche + Viral Memes)."],
      "/trends": ["trend_radar", "📡 Triggered Instagram & Meme Trend Radar."],
      "/audit": ["weekly_board", "📊 Triggered Data Analyst -> CEO Board Meeting + Live Media Kit update."],
      "/brands": ["brand_desk", "💼 Triggered Brand Deal Desk outreach pitch generator."],
    };

    if (text.startsWith("/target")) {
      const targetPayload = text.replace(/^\/target\s*/i, "").trim();
      ctx.waitUntil(
        (async () => {
          await dispatchGitHub(env, "set_target", { payload: targetPayload });
          await replyTelegram(env, chatId, `🎯 Target sent to CEO Agent: ${targetPayload || "(empty)"}`);
        })()
      );
    } else if (text.startsWith("/photo") || (extractTelegramFileId(msg) && msg.reply_to_message && (msg.reply_to_message.text || "").includes("PHOTO NEEDED"))) {
      const fileId = extractTelegramFileId(msg);
      const photoPayload = JSON.stringify({ file_id: fileId, caption: text });
      ctx.waitUntil(
        (async () => {
          await dispatchGitHub(env, "manual_photo", { payload: photoPayload });
          await replyTelegram(env, chatId, "📸 Got your photo! Rendering your card and publishing now...");
        })()
      );
    } else if (text.startsWith("/learn")) {
      const note = text.replace(/^\/learn\s*/i, "").trim();
      const fileId = extractTelegramFileId(msg);
      const learnPayload = JSON.stringify({ file_id: fileId, caption: note });
      ctx.waitUntil(
        (async () => {
          await dispatchGitHub(env, "manual_learn", { payload: learnPayload });
          await replyTelegram(env, chatId, "🧠 Sent to Corporate Daily Learner (Vision + Playbook versioning).");
        })()
      );
    } else if (text.startsWith("/status")) {
      ctx.waitUntil(
        replyTelegram(env, chatId, "✅ Zero Noise Cricket v2.0 FULL COMPANY ONLINE: All 7 Departments (News, Carousels, Remotion Reels, Evergreen History, Velocity Hype Edits, Community, CEO/Analyst/Learner & Monetization Desk).")
      );
    } else {
      for (const [cmd, [eventType, ack]] of Object.entries(commands)) {
        if (text.startsWith(cmd)) {
          ctx.waitUntil(
            (async () => {
              await dispatchGitHub(env, eventType, { trigger: "manual_telegram" });
              await replyTelegram(env, chatId, ack);
            })()
          );
          break;
        }
      }
    }

    return new Response("OK", { status: 200 });
  },
};
