// Command: /aicancel JOB_ID
const id = (params || "").trim().split(/\s+/)[0];
if (!id) return Bot.sendMessage("Usage: /aicancel JOB_ID");
const job = await db.bot.get("ai:job:" + id, null);
if (!job) return Bot.sendMessage("Job not found.");
if (String(job.user_id) !== String(user.id) && String(user.id) !== String(process.env.AI_ADMIN_ID)) {
  return Bot.sendMessage("You can only cancel your own jobs.");
}
if (job.delivered) return Bot.sendMessage("This job was already delivered.");
job.status = "CANCELLED";
job.cancelled_at = Date.now();
await db.bot.set("ai:job:" + id, job);
Bot.sendMessage("Job tracking cancelled. Note: this does not stop a GitHub Actions runner already in progress.");
