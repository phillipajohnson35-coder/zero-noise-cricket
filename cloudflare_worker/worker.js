/**
 * Zero Noise Cricket v2.0 — Complete Cloudflare Worker (₹0/month, Never Sleeps)
 *
 * PAUSE_AUTO_POSTS = true (default for 2-3 day pause on all news & feed posts):
 *   - PAUSED : breaking_news, daily_carousel, community_replies, external_sniper
 *   - ACTIVE : Competitor Outlier Scout (Every 12h: 3:00 AM & 3:00 PM IST), Daily Learning Report (7:30 AM IST),
 *              Creator Ideas (9:00 AM IST), 5x/day Hinglish Reels Hunter (TG drafts),
 *              trend_radar, hype_edit (draft), 10-min Render keep-alive ping, and all Telegram commands.
 *   -> To resume all news & posts, flip PAUSE_AUTO_POSTS = false (or set env var PAUSE_AUTO_POSTS="false") and Deploy.
 *
 * Active Schedules (UTC -> IST = UTC+5:30):
 *   - Every 10 min                       : Render gemini-web2api-go keep-alive ping
 *   - Every 3 hours                      : trend_radar
 *   - 21:30 & 09:30 UTC (3:00 AM/PM IST) : competitor_scout (every 12h round-robin half-batch, max 15/run)
 *   - 02:00 UTC (7:30 AM IST) Daily      : reel_insights_learn (Guaranteed Daily Learning Report on Telegram)
 *   - 03:30 UTC (9:00 AM IST) Daily      : creator_ideas (Top 4 Hinglish Reel Ideas -> Telegram)
 *   - 02:30 UTC (8:00 AM IST) Daily      : evergreen_reel (Hinglish Evergreen Mystery/Story — TG Draft)
 *   - 05:30 UTC (11:00 AM IST) Daily     : daily_reel (Hinglish Upcoming/IPL Deep Dive — TG Draft)
 *   - 08:30 UTC (2:00 PM IST) Daily      : evergreen_reel (Hinglish Evergreen Story — TG Draft)
 *   - 11:30 UTC (5:00 PM IST) Daily      : daily_reel (Smart Random Mix: Fresh <=48h News / Future Milestones / History)
 *   - 15:00 UTC (8:30 PM IST) Daily      : daily_reel (Prime-Time Hinglish Analysis — TG Draft)
 *   - 12:30 UTC (6:00 PM IST) Tue/Thu/Sat: hype_edit (Velocity / Beat-Sync — TG Draft)
 *   - 14:30 UTC Thu (8:00 PM IST)        : midweek_pulse
 *   - 15:30 UTC Sun (9:00 PM IST)        : weekly_board
 */

const DEFAULT_PAUSE_AUTO_POSTS = true;

function isAutoPostsPaused(env) {
  if (env && typeof env.PAUSE_AUTO_POSTS === "string" && env.PAUSE_AUTO_POSTS.trim() !== "") {
    return env.PAUSE_AUTO_POSTS.trim().toLowerCase() === "true";
  }
  return DEFAULT_PAUSE_AUTO_POSTS;
}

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
    const postsPaused = isAutoPostsPaused(env);

    ctx.waitUntil(
      (async () => {
        // 1. Keep Render free-tier gemini-web2api-go awake 24/7
        if (m % 10 === 0 && env.GEMINI_WEB_HEALTH_URL) {
          await fetch(env.GEMINI_WEB_HEALTH_URL, { method: "GET" }).catch(() => {});
        }

        // 2. Auto-publishing news & feed posts (PAUSED while postsPaused === true)
        if (!postsPaused) {
          if (m % 6 === 0) await dispatchGitHub(env, "breaking_news", { trigger: "cron_6m" });
          if (m % 20 === 0) await dispatchGitHub(env, "community_replies", { trigger: "cron_20m" });
          if (h === 7 && m === 30) await dispatchGitHub(env, "daily_carousel", { trigger: "1pm_ist" });
          if ((h === 7 || h === 15) && m === 0) await dispatchGitHub(env, "external_sniper", { trigger: "sniper_ist" });
        }

        // 3. Trend Radar (keeps Reels topics fresh)
        if (m === 0 && h % 3 === 0) await dispatchGitHub(env, "trend_radar", { trigger: "cron_3h" });

        // 3B. Intelligence Stack: Competitor Outliers (Every 12h: 3:00 AM & 3:00 PM IST) -> Daily Learning Report (7:30 AM) -> Ideas (9:00 AM)
        if (h === 21 && m === 30) await dispatchGitHub(env, "competitor_scout", { trigger: "3am_ist_outliers" });
        if (h === 9 && m === 30) await dispatchGitHub(env, "competitor_scout", { trigger: "3pm_ist_outliers" });
        if (h === 2 && m === 0) await dispatchGitHub(env, "reel_insights_learn", { trigger: "730am_ist_learn" });
        if (h === 3 && m === 30) await dispatchGitHub(env, "creator_ideas", { trigger: "9am_ist_ideas" });

        // 4. Hinglish Reels Hunter — 5x/day (Telegram drafts only)
        if (h === 2 && m === 30) await dispatchGitHub(env, "evergreen_reel", { trigger: "8am_ist_reel" });
        if (h === 5 && m === 30) await dispatchGitHub(env, "daily_reel", { trigger: "11am_ist_reel" });
        if (h === 8 && m === 30) await dispatchGitHub(env, "evergreen_reel", { trigger: "2pm_ist_reel" });
        if (h === 11 && m === 30) await dispatchGitHub(env, "daily_reel", { trigger: "5pm_ist_reel" });
        if (h === 15 && m === 0) await dispatchGitHub(env, "daily_reel", { trigger: "830pm_ist_reel" });

        // 5. Hype Edits (Telegram draft only) & Agency Brain
        if (h === 12 && m === 30 && (d === 2 || d === 4 || d === 6)) {
          await dispatchGitHub(env, "hype_edit", { trigger: "6pm_ist" });
        }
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

    // Handle inline Approve / Reject button clicks on Reel Drafts
    if (update.callback_query) {
      const cq = update.callback_query;
      const cqChatId = String((cq.message && cq.message.chat && cq.message.chat.id) || "");
      if (env.TELEGRAM_CHAT_ID && cqChatId !== String(env.TELEGRAM_CHAT_ID)) {
        return new Response("Unauthorized", { status: 200 });
      }
      const data = String(cq.data || "");
      const msgId = cq.message && cq.message.message_id;
      ctx.waitUntil(
        (async () => {
          // Dismiss button loading spinner immediately
          if (env.TELEGRAM_BOT_TOKEN && cq.id) {
            await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ callback_query_id: cq.id }),
            }).catch(() => {});
          }
          // Remove buttons so it cannot be tapped twice
          if (env.TELEGRAM_BOT_TOKEN && cqChatId && msgId) {
            await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/editMessageReplyMarkup`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ chat_id: cqChatId, message_id: msgId, reply_markup: { inline_keyboard: [] } }),
            }).catch(() => {});
          }
          if (data.startsWith("approve_reel:")) {
            const draftId = data.slice("approve_reel:".length).trim();
            await dispatchGitHub(env, "approve_reel", { payload: draftId });
            await replyTelegram(env, cqChatId, "🚀 Approved! Publishing your Reel WITH cover image to Instagram & Facebook now...");
          } else if (data.startsWith("reject_reel:")) {
            const draftId = data.slice("reject_reel:".length).trim();
            await dispatchGitHub(env, "reject_reel", { payload: draftId });
            await replyTelegram(env, cqChatId, "❌ Draft rejected — it will NOT be uploaded.");
          }
        })()
      );
      return new Response("OK", { status: 200 });
    }

    const msg = update.message || update.edited_message;
    if (!msg || !msg.chat) return new Response("OK", { status: 200 });

    const chatId = String(msg.chat.id);
    if (env.TELEGRAM_CHAT_ID && chatId !== String(env.TELEGRAM_CHAT_ID)) {
      return new Response("Unauthorized", { status: 200 });
    }

    const text = (msg.text || msg.caption || "").trim();
    const postsPaused = isAutoPostsPaused(env);
    const commands = {
      "/news": ["breaking_news", "⚡ Triggered Breaking News Scout + Visual QA."],
      "/carousel": ["daily_carousel", "🎠 Triggered Daily Carousel Studio."],
      "/reel": ["daily_reel", "🎬 Triggered Hinglish Viral Reel Studio (TG Draft)."],
      "/evergreen": ["evergreen_reel", "🏛️ Triggered Hinglish Evergreen Mystery Reel Studio (TG Draft)."],
      "/hype": ["hype_edit", "🔥 Triggered Velocity Beat-Sync Hype & Podcast Studio (TG Draft)."],
      "/sniper": ["external_sniper", "🎯 Triggered External Engagement Sniper."],
      "/trends": ["trend_radar", "📡 Triggered Instagram & Meme Trend Radar."],
      "/audit": ["weekly_board", "📊 Triggered Data Analyst -> CEO Board Meeting + Live Media Kit update."],
      "/brands": ["brand_desk", "💼 Triggered Brand Deal Desk outreach pitch generator."],
      "/learnreels": ["reel_insights_learn", "🧠 Running Daily Learning Report & Reels Insights Playbook update..."],
      "/ideas": ["creator_ideas", "💡 Creator Assistant is scouting today's top 4 Hinglish Reel ideas..."],
      "/outliers": ["competitor_scout", "🕵️ Scanning your tracked competitors for 2x+ viral Outlier Reels..."],
    };

    if (text.startsWith("/competitors")) {
      const compPayload = text.replace(/^\/competitors\s*/i, "").trim();
      ctx.waitUntil(
        (async () => {
          await dispatchGitHub(env, "manage_competitors", { payload: compPayload });
          await replyTelegram(env, chatId, "🕵️ Updating your Competitor Outlier Scout list...");
        })()
      );
    } else if (text.startsWith("/target")) {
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
    } else if (text.startsWith("/learn") && !text.startsWith("/learnreels")) {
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
      const postState = postsPaused
        ? "⏸️ News & Feed Auto-Posts PAUSED | 🎬 Hinglish Reels Hunter + Competitor Outlier Scout ACTIVE"
        : "✅ All 7 Departments ACTIVE (News, Carousels, Hinglish Reels, Competitor Scout, Daily Learning)";
      ctx.waitUntil(
        replyTelegram(
          env,
          chatId,
          `Zero Noise Cricket v2.0 ONLINE\n${postState}\n\nCommands: /reel /evergreen /ideas /outliers /competitors /learnreels /status`
        )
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
