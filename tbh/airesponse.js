// Command: /airesponse JOB_ID
// Manual result retrieval and delivery. The poller uses the same result validation.
const id = (params || "").trim().split(/\s+/)[0];
if (!id) return Bot.sendMessage("Usage: /airesponse JOB_ID");
const job = await db.bot.get("ai:job:" + id, null);
if (!job) return Bot.sendMessage("Job not found: " + id);
if (job.delivered) return Bot.sendMessage("This result was already delivered.");
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("Missing GitHub ENV configuration.");
try {
  const url = "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/contents/data/jobs/" + encodeURIComponent(id) + ".json";
  const r = await HTTP.get(url, {
    headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28" },
    timeout: 12000, responseType: "text"
  });
  if (r.status === 404) return Bot.sendMessage("Result is not ready yet. GitHub may still be processing.\nJob: " + id);
  if (!r.ok) return Bot.sendMessage("GitHub result error: HTTP " + r.status);
  const data = typeof r.data === "string" ? JSON.parse(r.data) : r.data;
  if (!data || data.job_id !== id) return Bot.sendMessage("Invalid result received from GitHub.");
  const status = String(data.status || "").toUpperCase();
  if (status !== "COMPLETED") return Bot.sendMessage("GitHub job status: " + data.status + (data.error ? "\n" + data.error.message : ""));
  const result = String(data.result || data.answer || "");
  const sent = await Api.sendMessage({ chat_id: job.chat_id, text: result.slice(0, Number(process.env.AI_MAX_OUTPUT || 3500)) });
  if (sent && sent.ok === false) throw new Error(sent.description || "Telegram rejected the message.");
  job.status = "DELIVERED";
  job.delivered = true;
  job.delivered_at = Date.now();
  await db.bot.set("ai:job:" + id, job);
  Bot.sendMessage("Result successfully delivered to the original requester.");
} catch (e) {
  Bot.sendMessage("Result received error: " + String(e).slice(0, 300));
}
