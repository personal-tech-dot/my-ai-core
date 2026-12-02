// Command: /airetry JOB_ID — creates a new job using the original prompt.
const id = (params || "").trim().split(/\s+/)[0];
if (!id) return Bot.sendMessage("Usage: /airetry JOB_ID");
const old = await db.bot.get("ai:job:" + id, null);
if (!old) return Bot.sendMessage("Job not found.");
if (String(old.user_id) !== String(user.id) && String(user.id) !== String(process.env.AI_ADMIN_ID)) {
  return Bot.sendMessage("You can only retry your own jobs.");
}
if (!["SUBMIT_FAILED", "FAILED", "TIMEOUT", "DELIVERY_FAILED"].includes(old.status)) {
  return Bot.sendMessage("This job cannot be retried from status: " + old.status);
}
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("Missing GitHub ENV configuration.");
const newId = "job_" + Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 10);
const job = { ...old, job_id: newId, status: "SUBMITTING", created_at: Date.now(), attempts: 0, delivered: false, last_error: null };
await db.bot.set("ai:job:" + newId, job);
try {
  const r = await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/actions/workflows/ai-worker.yml/dispatches", {
    headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
    body: { ref: process.env.GITHUB_REF || "main", inputs: { job_id: newId, prompt: old.prompt, requester: String(old.user_id) } },
    timeout: 15000, responseType: "json"
  });
  if (!r.ok) {
    job.status = "SUBMIT_FAILED"; job.last_error = "GitHub HTTP " + r.status;
    await db.bot.set("ai:job:" + newId, job);
    return Bot.sendMessage("Retry submission failed: HTTP " + r.status);
  }
  job.status = "SUBMITTED"; job.submitted_at = Date.now();
  await db.bot.set("ai:job:" + newId, job);
  Bot.sendMessage("Retry submitted. New job ID: " + newId + "\nThe result will be delivered automatically.");
} catch (e) {
  job.status = "SUBMIT_FAILED"; job.last_error = String(e);
  await db.bot.set("ai:job:" + newId, job);
  Bot.sendMessage("Retry failed: " + String(e).slice(0, 250));
}
