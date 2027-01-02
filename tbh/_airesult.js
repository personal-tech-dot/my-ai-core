/**#command
id: 9245409738
name: /airesult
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

const jobId = String(params || "").trim().split(/\s+/)[0];
if (!/^[A-Za-z0-9_-]{8,80}$/.test(jobId)) {
  Bot.sendMessage("အသုံးပြုပုံ: /airesult JOB_ID");
  return;
}

const token = process.env.GH_TOKEN;
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";

if (!token || !owner || !repo) {
  Bot.sendMessage("TBH ENV тохиргоог шалгана уу.");
  return;
}

const url = "https://api.github.com/repos/" +
  encodeURIComponent(owner) + "/" + encodeURIComponent(repo) +
  "/contents/data/jobs/" + encodeURIComponent(jobId) +
  ".json?ref=" + encodeURIComponent(ref);

try {
  const res = await HTTP.get(url, {
    headers: {
      "Authorization": "Bearer " + token,
      "Accept": "application/vnd.github.raw+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    timeout: 15000,
    responseType: "text"
  });

  if (res.status === 404) {
    Bot.sendMessage("အဖြေ မရောက်သေးပါ။ Хэсэг хүлээгээд дахин шалгаарай.");
    return;
  }
  if (!res.ok) {
    Bot.sendMessage("Result авахад алдаа гарлаа။ HTTP " + res.status);
    return;
  }

  const data = typeof res.data === "string" ? JSON.parse(res.data) : res.data;
  if (!data || data.job_id !== jobId) {
    Bot.sendMessage("GitHub-оос ирсэн result тохирохгүй байна.");
    return;
  }

  const status = String(data.status || "").toLowerCase();
  if (status !== "completed") {
    Bot.sendMessage("Job status: " + (data.status || "unknown"));
    return;
  }

  const answer = String(data.answer || "");
  if (!answer) {
    Bot.sendMessage("Result хоосон байна.");
    return;
  }

  const safeAnswer = answer.slice(0, 3500)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  Bot.sendMessage(safeAnswer);
} catch (e) {
  Bot.sendMessage("Result уншихад алдаа гарлаа: " + String(e).slice(0, 250));
}