/**#command
id: 8294162293
name: /ai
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

const prompt = String(params || "").trim();
if (!prompt) {
  Bot.sendMessage("အသုံးပြုပုံ: /ai မေးခွန်း သို့မဟုတ် တွက်ချက်မှု");
  return;
}
if (prompt.length > 4000) {
  Bot.sendMessage("စာသားအများဆုံး 4,000 လုံးအထိသာ လက်ခံပါသည်။");
  return;
}

const token = process.env.GH_TOKEN;
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";

if (!token || !owner || !repo) {
  Bot.sendMessage("TBH ENV တွင် GH_TOKEN, GITHUB_OWNER, GITHUB_REPO ကို စစ်ဆေးပါ။");
  return;
}

const jobId = "job_" + Date.now().toString(36) + "_" +
  Math.random().toString(36).slice(2, 10);
const url = "https://api.github.com/repos/" +
  encodeURIComponent(owner) + "/" + encodeURIComponent(repo) +
  "/actions/workflows/ai-worker.yml/dispatches";

try {
  const res = await HTTP.post(url, {
    body: { ref: ref, inputs: { job_id: jobId, prompt: prompt } },
    headers: {
      "Authorization": "Bearer " + token,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    timeout: 15000,
    responseType: "json"
  });

  if (!res.ok) {
    Bot.sendMessage("GitHub request မအောင်မြင်ပါ။ HTTP " + res.status +
      " — token permission၊ repository နှင့် workflow ကို စစ်ဆေးပါ။");
    return;
  }

  Bot.sendMessage("အလုပ်တင်ပြီးပါပြီ။ ခဏစောင့်ပြီး\n/airesult " + jobId +
    "\nဖြင့် အဖြေကိုယူပါ။");
} catch (e) {
  Bot.sendMessage("GitHub သို့ ဆက်သွယ်မရပါ: " + String(e).slice(0, 250));
}