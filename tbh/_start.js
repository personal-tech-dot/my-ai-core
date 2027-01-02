/**#command
id: 9400462192
name: /start
answer: HELLO! TBH BOT IS ONLINE.
keyboard: 
parse_mode: html
aliases: 
allow_only_group: false
need_reply: false
case_insensitive: true
is_web: 0
folder: 
#command**/

// Command: /start
if (!user || user.id === undefined || user.id === null) {
  return Bot.sendMessage("Telegram user ကို မသိရှိနိုင်ပါ။ /start ကို သင့်ကိုယ်ပိုင် account မှ ပြန်စမ်းပါ။");
}

const userId = String(user.id);
if (!/^\d+$/.test(userId)) {
  return Bot.sendMessage("Telegram user ID မမှန်ကန်ပါ။ TBH ရှိ user context ကို စစ်ဆေးပါ။");
}
if (user.is_bot === true) {
  return Bot.sendMessage("Bot account များအတွက် user profile ဖန်တီးမပေးပါ။");
}

const firstName = String(user.first_name || user.firstName || "").trim();
const lastName = String(user.last_name || user.lastName || "").trim();
const username = String(user.username || "").trim().replace(/^@/, "");
const displayName = [firstName, lastName].filter(Boolean).join(" ") || username || "Telegram user";
const now = new Date().toISOString();

try {
  const existing = await db.user.get("profile", null);

  if (existing && typeof existing === "object" &&
      existing.telegram_id !== undefined &&
      String(existing.telegram_id) !== userId) {
    return Bot.sendMessage(
      "သိမ်းထားသော profile ID နှင့် လက်ရှိ Telegram account မကိုက်ညီပါ။ " +
      "Profile ကို မပြောင်းလဲထားပါ။ TBH user database ကို စစ်ဆေးပါ။"
    );
  }

  const isNewProfile = !existing || typeof existing !== "object";
  const profile = {
    ...(isNewProfile ? {} : existing),
    telegram_id: userId,
    first_name: firstName,
    last_name: lastName,
    username: username,
    display_name: displayName,
    registered_at: isNewProfile ? now : (existing.registered_at || now),
    last_seen_at: now
  };

  const saved = await db.user.set("profile", profile);
  if (saved && saved.ok === false) {
    return Bot.sendMessage("Profile သိမ်းဆည်းမရပါ။ TBH user database permission ကို စစ်ဆေးပါ။");
  }

  Bot.sendMessage(
    (isNewProfile ? "Profile ဖန်တီးပြီးပါပြီ။" : "Profile စစ်ဆေးပြီးပါပြီ။") +
    "\nအမည်: " + displayName +
    "\nTelegram ID: " + userId +
    (username ? "\nUsername: @" + username : "") +
    "\nအသုံးပြုရန် /help ကိုနှိပ်ပါ။"
  );
} catch (error) {
  Bot.sendMessage("Profile စစ်ဆေးရာတွင် အမှားဖြစ်နေပါသည်။ " + String(error).slice(0, 250));
}