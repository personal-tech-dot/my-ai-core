/**#command
id: 3903275284
name: /ghread
answer: 
keyboard: 
parse_mode: html
aliases: 
allow_only_group: false
need_reply: false
case_insensitive: true
is_web: 0
folder: 
#command**/

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const token = process.env.GITHUB_TOKEN;
const branch = process.env.GITHUB_REF || "main";

if (!owner || !repo || !token) {
  return Bot.sendMessage("GitHub configuration is incomplete.");
}

let path = params ? params.trim() : "";

if (!path) {
  return Bot.sendMessage("Usage: /ghread README.md");
}

let apiPath = path.split("/")
  .map(encodeURIComponent).join("/");

let url = "https://api.github.com/repos/" +
  encodeURIComponent(owner) + "/" +
  encodeURIComponent(repo) + "/contents/" +
  apiPath + "?ref=" + encodeURIComponent(branch);

let res = await HTTP.get(url, {
  headers: {
    Authorization: "Bearer " + token,
    Accept: "application/vnd.github.raw+json",
    "X-GitHub-Api-Version": "2026-03-10"
  },
  responseType: "text",
  timeout: 15000
});

if (!res.ok) {
  return Bot.sendMessage(
    "GitHub Error: " + res.status +
    "\n" + (res.data?.message || res.error?.message || "Unknown error")
  );
}

let content = typeof res.data === "string"
  ? res.data
  : res.content;

if (typeof content !== "string") {
  return Bot.sendMessage("Could not read file content.");
}

if (content.length > 3500) {
  content = content.slice(0, 3500) +
    "\n\n[Output truncated. File is larger than Telegram message limit.]";
}

Bot.sendMessage("📄 " + path + "\n\n" + content);
