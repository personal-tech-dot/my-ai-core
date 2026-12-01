// TeleBotHost command: /compute
// Examples:
// /compute sum 12, 30, 8
// /compute mean 10, 20, 30
// /compute sort_numbers 8, 1, 5
// /compute text_stats Hello from my AI

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GITHUB_TOKEN;

if (!owner || !repo || !token) {
  return Bot.sendMessage("GitHub configuration missing. Set GITHUB_OWNER, GITHUB_REPO and GITHUB_TOKEN.");
}

const raw = String(params || "").trim();
const match = raw.match(/^([a-z_]+)\s+([\s\S]+)$/i);

if (!match) {
  return Bot.sendMessage(
    "Usage:\n" +
    "/compute sum 12, 30, 8\n" +
    "/compute mean 10, 20, 30\n" +
    "/compute sort_numbers 8, 1, 5\n" +
    "/compute text_stats Hello from my AI"
  );
}

const operation = match[1].toLowerCase();
const input = match[2].trim();
const allowed = ["sum", "mean", "sort_numbers", "text_stats"];

if (!allowed.includes(operation)) {
  return Bot.sendMessage("Unsupported operation. Allowed: " + allowed.join(", "));
}

let payload;
if (operation === "text_stats") {
  if (input.length > 10000) return Bot.sendMessage("Text is too long (maximum 10000 characters).");
  payload = { text: input };
} else {
  const numbers = input.split(/[,\s]+/).filter(Boolean).map(Number);
  if (!numbers.length || numbers.length > 1000 || !numbers.every(Number.isFinite)) {
    return Bot.sendMessage("Please provide 1 to 1000 valid numbers separated by commas or spaces.");
  }
  payload = { numbers };
}

const requestId = "r" + Date.now().toString(36) + String(user.id).replace(/[^0-9]/g, "").slice(-8);

const url = `https://api.github.com/repos/${owner}/${repo}/actions/workflows/compute.yml/dispatches`;
const res = await HTTP.post(url, {
  headers: {
    Authorization: "Bearer " + token,
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28"
  },
  body: {
    ref,
    inputs: {
      request_id: requestId,
      operation,
      payload_json: JSON.stringify(payload)
    }
  },
  timeout: 15000
});

if (!res.ok) {
  return Bot.sendMessage(
    "Could not start GitHub computation. HTTP " + res.status +
    ". Check Actions write permission and that compute.yml exists on the default branch."
  );
}

let runId = res.data && (res.data.workflow_run_id || res.data.run_id);
await db.user.set("gh_compute_job", {
  request_id: requestId,
  run_id: runId || null,
  operation,
  created_at: Date.now()
});

Bot.sendMessage(
  "Computation queued on GitHub Actions.\n" +
  "Operation: " + operation + "\n" +
  "Request: " + requestId + "\n\n" +
  "Use /compute_result to retrieve the result when finished."
);
