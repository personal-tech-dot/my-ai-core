/**#command
id: 6109469924
name: /ghls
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
let apiPath = path
  ? path.split("/").map(encodeURIComponent).join("/")
  : "";

let url = "https://api.github.com/repos/" +
  encodeURIComponent(owner) + "/" +
  encodeURIComponent(repo) + "/contents/" +
  apiPath + "?ref=" + encodeURIComponent(branch);

let res = await HTTP.get(url, {
  headers: {
    Authorization: "Bearer " + token,
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2026-03-10"
  },
  responseType: "json",
  timeout: 15000
});

if (!res.ok) {
  return Bot.sendMessage(
    "GitHub Error: " + res.status +
    "\n" + (res.data?.message || res.error?.message || "Unknown error")
  );
}

if (!Array.isArray(res.data)) {
  return Bot.sendMessage("This path is a file, not a directory.");
}

let output = res.data.map(item =>
  (item.type === "dir" ? "📁 " : "📄 ") + item.path
).join("\n");

Bot.sendMessage(output || "Directory is empty.");
