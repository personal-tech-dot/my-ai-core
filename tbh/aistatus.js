// Command: /aistatus JOB_ID
const id = (params || "").trim().split(/\s+/)[0];
if (!id) return Bot.sendMessage("Usage: /aistatus JOB_ID");
const job = await db.bot.get("ai:job:" + id, null);
if (!job) return Bot.sendMessage("Job not found: " + id);
Bot.sendMessage(
  "Job: " + job.job_id +
  "\nStatus: " + job.status +
  "\nCreated: " + new Date(job.created_at).toISOString() +
  "\nAttempts: " + (job.attempts || 0) +
  "\nDelivered: " + (job.delivered ? "Yes" : "No") +
  (job.last_error ? "\nLast error: " + job.last_error : "")
);
