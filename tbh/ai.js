// Command: /ai
// Usage: /ai your question
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GH_TOKEN;
const prompt = (params || "").trim();

if (!owner || !repo || !token) {
  return Bot.sendMessage("AI setup error: missing GITHUB_OWNER, GITHUB_REPO, or GH_TOKEN.");
}
if (!prompt) {
  return Bot.sendMessage("Usage: /ai your question");
}
if (prompt.length > 3000) {
  return Bot.sendMessage("Your request is too long. Maximum: 3000 characters.");
}

const jobId = "job_" + Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 10);
const job = {
  job_id: jobId,
  status: "SUBMITTING",
  chat_id: chat.id,
  user_id: user.id,
  prompt: prompt,
  created_at: Date.now(),
  attempts: 0,
  delivered: false
};

const saved = await db.bot.set("ai:job:" + jobId, job);
if (saved && saved.ok === false) {
  return Bot.sendMessage("Could not save your request. Please try again.");
}

Bot.sendMessage("Request received. Submitting to GitHub…\nJob: " + jobId);

try {
  const url = "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" +
    encodeURIComponent(repo) + "/actions/workflows/ai-worker.yml/dispatches";
  const response = await HTTP.post(url, {
    headers: {
      "Authorization": "Bearer " + token,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    body: {
      ref: ref,
      inputs: {
        job_id: jobId,
        prompt: prompt,
        requester: String(user.id)
      }
    },
    timeout: 15000,
    responseType: "json"
  });

  if (!response.ok) {
    job.status = "SUBMIT_FAILED";
    job.last_error = "GitHub HTTP " + response.status;
    await db.bot.set("ai:job:" + jobId, job);
    let advice = response.status === 401 ? "Check GH_TOKEN." :
      response.status === 403 ? "Check PAT repository access and Actions/Contents permissions." :
      response.status === 404 ? "Check repository name and workflow file." :
      "Please try again later.";
    return Bot.sendMessage("GitHub request failed (" + response.status + "). " + advice + "\nJob: " + jobId);
  }

  job.status = "SUBMITTED";
  job.submitted_at = Date.now();
  await db.bot.set("ai:job:" + jobId, job);
  Bot.sendMessage("GitHub accepted the job. Processing has started.\nI'll send the result automatically when it is ready.\nJob: " + jobId);
} catch (error) {
  job.status = "SUBMIT_FAILED";
  job.last_error = String(error).slice(0, 500);
  await db.bot.set("ai:job:" + jobId, job);
  Bot.sendMessage("Could not contact GitHub. Your job was saved but not submitted.\nError: " + String(error).slice(0, 250) + "\nUse /airetry " + jobId);
}
