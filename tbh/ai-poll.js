// Command: /ai-poll
// Configure the TBH scheduler to run this command every 1 minute.
// It can also be run manually by the configured administrator.
const adminId = process.env.AI_ADMIN_ID;
const callerId = user && user.id ? String(user.id) : null;
if (adminId && callerId && callerId !== String(adminId)) {
  return Bot.sendMessage("Not authorized.");
}

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GH_TOKEN;
if (!owner || !repo || !token) {
  return Bot.sendMessage("Poller configuration error: missing GitHub ENV settings.");
}

const all = await db.bot.getAll({ offset: 0, limit: 500 });
let checked = 0, delivered = 0, failed = 0, waiting = 0;
const now = Date.now();
const timeoutMs = 30 * 60 * 1000;

for (const [key, job] of Object.entries(all || {})) {
  if (!key.startsWith("ai:job:") || !job || typeof job !== "object") continue;
  if (!["SUBMITTED", "PROCESSING", "DELIVERY_FAILED"].includes(job.status)) continue;
  if (job.delivered || job.status === "CANCELLED") continue;

  checked++;
  if (now - Number(job.created_at || now) > timeoutMs) {
    job.status = "TIMEOUT";
    job.last_error = "No result file received within 30 minutes.";
    await db.bot.set(key, job);
    failed++;
    if (job.chat_id) {
      try { await Api.sendMessage({ chat_id: job.chat_id, text: "AI request timed out. Job: " + job.job_id }); } catch (_) {}
    }
    continue;
  }

  // Simple persisted lock to reduce duplicate deliveries during overlapping polls.
  const lockKey = "ai:lock:" + job.job_id;
  const lock = await db.bot.get(lockKey, 0);
  if (lock && now - Number(lock) < 120000) continue;
  await db.bot.set(lockKey, now, { ttl: 180 });

  try {
    const path = "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" +
      encodeURIComponent(repo) + "/contents/data/jobs/" + encodeURIComponent(job.job_id) + ".json";
    const response = await HTTP.get(path, {
      headers: {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28"
      },
      timeout: 12000,
      responseType: "text"
    });

    if (response.status === 404) {
      job.status = "PROCESSING";
      job.attempts = Number(job.attempts || 0) + 1;
      await db.bot.set(key, job);
      waiting++;
      continue;
    }
    if (!response.ok) {
      job.last_error = "GitHub result fetch HTTP " + response.status;
      job.attempts = Number(job.attempts || 0) + 1;
      if ([401, 403].includes(response.status)) {
        job.status = "DELIVERY_FAILED";
        failed++;
        if (process.env.AI_ADMIN_ID) {
          try { await Api.sendMessage({ chat_id: Number(process.env.AI_ADMIN_ID), text: "AI poller GitHub error " + response.status + " for " + job.job_id }); } catch (_) {}
        }
      } else {
        waiting++;
      }
      await db.bot.set(key, job);
      continue;
    }

    let result;
    try {
      result = typeof response.data === "string" ? JSON.parse(response.data) : response.data;
    } catch (_) {
      job.status = "DELIVERY_FAILED";
      job.last_error = "Invalid JSON returned by GitHub.";
      await db.bot.set(key, job);
      failed++;
      continue;
    }

    const resultStatus = String(result && result.status || "").toUpperCase();
    if (!result || result.job_id !== job.job_id || !["COMPLETED", "FAILED"].includes(resultStatus)) {
      job.status = "DELIVERY_FAILED";
      job.last_error = "Invalid or mismatched GitHub result.";
      await db.bot.set(key, job);
      failed++;
      continue;
    }

    if (resultStatus === "FAILED") {
      job.status = "FAILED";
      job.last_error = result.error && result.error.message ? result.error.message : "GitHub worker failed.";
      await db.bot.set(key, job);
      try { await Api.sendMessage({ chat_id: job.chat_id, text: "AI processing failed.\nJob: " + job.job_id + "\n" + job.last_error.slice(0, 500) }); } catch (_) {}
      failed++;
      continue;
    }

    const maxOutput = Number(process.env.AI_MAX_OUTPUT || 3500);
    const resultText = String(result.result || result.answer || "");
    const answer = resultText.slice(0, maxOutput);
    if (!answer) {
      job.status = "DELIVERY_FAILED";
      job.last_error = "GitHub result was empty.";
      await db.bot.set(key, job);
      failed++;
      continue;
    }

    const telegramResult = await Api.sendMessage({
      chat_id: job.chat_id,
      text: answer + (resultText.length > maxOutput ? "\n\n[Result shortened. Job: " + job.job_id + "]" : "")
    });
    if (telegramResult && telegramResult.ok === false) {
      throw new Error(telegramResult.description || "Telegram rejected the message.");
    }

    job.status = "DELIVERED";
    job.delivered = true;
    job.delivered_at = Date.now();
    job.completed_at = result.completed_at || Date.now();
    await db.bot.set(key, job);
    delivered++;
  } catch (error) {
    job.status = "DELIVERY_FAILED";
    job.last_error = String(error).slice(0, 500);
    job.attempts = Number(job.attempts || 0) + 1;
    await db.bot.set(key, job);
    failed++;
  } finally {
    await db.bot.del(lockKey);
  }
}

if (!user || !adminId || String(user.id) === String(adminId)) {
  Bot.sendMessage("AI poll complete.\nChecked: " + checked + "\nDelivered: " + delivered + "\nWaiting: " + waiting + "\nErrors: " + failed);
}
