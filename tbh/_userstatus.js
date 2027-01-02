/**#command
id: 9233693621
name: /userstatus
answer: 
keyboard: 
parse_mode: html
aliases: 
allow_only_group: false
need_reply: false
case_insensitive: false
is_web: 0
folder: 
#command**/

// Command: /userstatus
if (!user) {
  return Bot.sendMessage("Could not identify your Telegram account.");
}

if (!chat || chat.type !== "private" || String(chat.id) !== String(user.id)) {
  return Bot.sendMessage("Please check your status in a private chat with the bot.");
}

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GH_TOKEN;

if (!owner || !repo || !token) {
  return Bot.sendMessage("GitHub configuration is missing.");
}

const userUrl =
  "https://api.github.com/repos/" +
  encodeURIComponent(owner) + "/" +
  encodeURIComponent(repo) +
  "/contents/data/users.json?ref=" +
  encodeURIComponent(ref);

const response = await HTTP.get(userUrl, {
  headers: {
    "Authorization": "Bearer " + token,
    "Accept": "application/vnd.github.raw+json",
    "X-GitHub-Api-Version": "2022-11-28"
  },
  timeout: 15000,
  responseType: "text"
});

if (response.status === 404) {
  return Bot.sendMessage(
    "Your account status\n\n" +
    "User ID | pending\n" +
    "Access  | OFF\n" +
    "Reason  | /start not registered"
  );
}

if (!response.ok) {
  return Bot.sendMessage("Could not check your status (HTTP " + response.status + ").");
}

let catalog;
try {
  catalog =
    typeof response.data === "string"
      ? JSON.parse(response.data)
      : response.data;
} catch (error) {
  return Bot.sendMessage("The saved user access file is invalid.");
}

const record =
  catalog && Array.isArray(catalog.users)
    ? catalog.users.find(item => String(item.user_id) === String(user.id))
    : null;

if (!record) {
  return Bot.sendMessage(
    "Your account status\n\n" +
    "User ID | " + String(user.id) + "\n" +
    "Access  | OFF\n" +
    "Reason  | Pending admin approval\n\n" +
    "Please send /start first."
  );
}

if (record.accessible === true) {
  return Bot.sendMessage(
    "Your account status\n\n" +
    "User ID | " + String(user.id) + "\n" +
    "Access  | ON\n" +
    "Search  | Allowed\n" +
    "Copy    | Allowed"
  );
}

return Bot.sendMessage(
  "Your account status\n\n" +
  "User ID | " + String(user.id) + "\n" +
  "Access  | OFF\n" +
  "Reason  | Pending or revoked\n\n" +
  "Contact the admin for approval."
);