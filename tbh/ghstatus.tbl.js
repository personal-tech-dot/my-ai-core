// TeleBotHost command: /ghstatus
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GITHUB_TOKEN;

if (!owner || !repo || !token) {
  return Bot.sendMessage("GitHub configuration missing. Set GITHUB_OWNER, GITHUB_REPO and GITHUB_TOKEN in TBH ENV.");
}

const url = `https://api.github.com/repos/${owner}/${repo}/contents/brain/config.json?ref=${encodeURIComponent(ref)}`;

const res = await HTTP.get(url, {
  headers: {
    Authorization: "Bearer " + token,
    Accept: "application/vnd.github.raw+json",
    "X-GitHub-Api-Version": "2022-11-28"
  },
  timeout: 15000
});

if (!res.ok) {
  return Bot.sendMessage("GitHub connection failed: HTTP " + res.status + ". Check repository name, token and Contents read permission.");
}

let cfg = res.data;
if (typeof cfg === "string") {
  try { cfg = JSON.parse(cfg); }
  catch (e) { return Bot.sendMessage("GitHub responded, but config.json was not valid JSON."); }
}

Bot.sendMessage(
  "GitHub AI Core: CONNECTED\n" +
  "Repository: " + owner + "/" + repo + "\n" +
  "Version: " + (cfg.version || "unknown") + "\n" +
  "AI: " + (cfg.name || "configured") + "\n" +
  "Branch: " + ref
);
