/**#command
id: 4829199428
name: /ghsend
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

// 1. Check user input
const prompt = (params || "").trim();

if (!prompt) {
  return Bot.sendMessage(
    "အသုံးပြုပုံ:\n/ghsend မေးချင်တဲ့အကြောင်းအရာ"
  );
}

// 2. Read GitHub settings
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const token = process.env.GH_TOKEN;

if (!owner || !repo || !token) {
  return Bot.sendMessage(
    "Configuration error: GitHub settings missing."
  );
}

// 3. Create Job ID
const jobId = "job_" + Date.now() + "_" + user.id;

// 4. GitHub API URL
const url =
  "https://api.github.com/repos/" +
  owner + "/" + repo + "/dispatches";

// 5. Send request to GitHub
try {
  const res = await HTTP.post(url, {
    headers: {
      "Accept": "application/vnd.github+json",
      "Authorization": "Bearer " + token,
      "X-GitHub-Api-Version": "2022-11-28"
    },
    body: {
      event_type: "ai_request",
      client_payload: {
        job_id: jobId,
        prompt: prompt,
        chat_id: chat.id
      }
    },
    timeout: 15000
  });

  // 6. Check GitHub response
  if (res.status === 204) {
    return Bot.sendMessage(
      "GitHub request accepted.\n" +
      "Job ID: " + jobId +
      "\nStatus: Dispatched"
    );
  }

  return Bot.sendMessage(
    "GitHub request failed.\n" +
    "HTTP Status: " + res.status +
    "\nPlease check GitHub permissions and workflow."
  );

} catch (error) {
  Bot.sendMessage(
    "GitHub connection error:\n" +
    String(error)
  );
}
