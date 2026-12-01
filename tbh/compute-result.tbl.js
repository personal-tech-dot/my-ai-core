// TeleBotHost command: /compute_result
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GITHUB_TOKEN;

if (!owner || !repo || !token) {
  return Bot.sendMessage("GitHub configuration missing.");
}

const job = await db.user.get("gh_compute_job", null);
if (!job || !job.request_id) {
  return Bot.sendMessage("No computation job found. Start one with /compute.");
}

if (job.run_id) {
  const runUrl = `https://api.github.com/repos/${owner}/${repo}/actions/runs/${job.run_id}`;
  const runRes = await HTTP.get(runUrl, {
    headers: {
      Authorization: "Bearer " + token,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    timeout: 15000
  });

  if (runRes.ok && runRes.data.status !== "completed") {
    return Bot.sendMessage("GitHub computation is still running. Try /compute_result again shortly.");
  }
  if (runRes.ok && runRes.data.conclusion !== "success") {
    return Bot.sendMessage("GitHub computation failed: " + runRes.data.conclusion);
  }
}

const resultUrl = `https://api.github.com/repos/${owner}/${repo}/contents/runtime/results/${job.request_id}.json?ref=${encodeURIComponent(ref)}`;
const resultRes = await HTTP.get(resultUrl, {
  headers: {
    Authorization: "Bearer " + token,
    Accept: "application/vnd.github.raw+json",
    "X-GitHub-Api-Version": "2022-11-28"
  },
  timeout: 15000
});

if (!resultRes.ok) {
  return Bot.sendMessage(
    "Result is not available yet (HTTP " + resultRes.status +
    "). Try again in a few seconds."
  );
}

let result = resultRes.data;
if (typeof result === "string") {
  try { result = JSON.parse(result); }
  catch (e) { return Bot.sendMessage("Could not parse the GitHub result."); }
}

if (!result.ok) {
  return Bot.sendMessage("Computation error: " + (result.error || "unknown error"));
}

await db.user.del("gh_compute_job");

Bot.sendMessage(
  "GitHub computation complete.\n" +
  "Operation: " + result.operation + "\n" +
  "Result:\n" + JSON.stringify(result.result, null, 2)
);
