// Command: /aidiagnostic
const checks = {
  GITHUB_OWNER: !!process.env.GITHUB_OWNER,
  GITHUB_REPO: !!process.env.GITHUB_REPO,
  GH_TOKEN: !!process.env.GH_TOKEN,
  GITHUB_REF: !!(process.env.GITHUB_REF || "main")
};
const lines = Object.entries(checks).map(([k, v]) => k + ": " + (v ? "configured" : "MISSING"));
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN;
if (owner && repo && token) {
  try {
    const r = await HTTP.get("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo), {
      headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json" },
      timeout: 10000, responseType: "json"
    });
    lines.push("GitHub API: " + (r.ok ? "reachable" : "HTTP " + r.status));
  } catch (e) { lines.push("GitHub API: ERROR " + String(e).slice(0, 150)); }
}
Bot.sendMessage("my-ai-core diagnostics\n" + lines.join("\n") +
  "\nScheduler: configure /ai-poll to run every minute." +
  "\nReminder: GitHub Actions acceptance is not the final result.");
