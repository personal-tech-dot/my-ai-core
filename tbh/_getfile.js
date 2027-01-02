/**#command
id: 522063103
name: /getfile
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


const callback = update && update.callback_query;

if (!callback) {
  Bot.sendMessage("ဒီ Command ကို Search Result ထဲက Get File ခလုတ်မှသာ အသုံးပြုနိုင်ပါတယ်။");
  return;
}

await Api.answerCallbackQuery({
  callback_query_id: callback.id,
  text: "ဖိုင်ကို စစ်ဆေးနေပါတယ်..."
});

try {
  // 1. Callback Data မှ Index ယူခြင်း
  const callbackData = String(callback.data || "");
  const match = callbackData.match(/^getfile\s+(\d+)$/i);

  if (!match) {
    Bot.sendMessage("❌ Get File Data မမှန်ပါ။");
    return;
  }

  const index = Number(match[1]);

  // 2. Search State ဖတ်ခြင်း
  const state = await db.user.get("search_state", null);

  if (!state || !Array.isArray(state.ids)) {
    Bot.sendMessage("❌ Search သက်တမ်းကုန်သွားပါပြီ။ /search ဖြင့် ပြန်ရှာပါ။");
    return;
  }

  if (
    !state.created_at ||
    Date.now() - state.created_at > 3600000
  ) {
    Bot.sendMessage("❌ Search သက်တမ်းကုန်သွားပါပြီ။ /search ဖြင့် ပြန်ရှာပါ။");
    return;
  }

  if (index < 0 || index >= state.ids.length) {
    Bot.sendMessage("❌ Result Index မမှန်ပါ။");
    return;
  }

  const itemId = state.ids[index];

  // 3. GitHub Environment
  const env = process.env || {};
  const token = env.GH_TOKEN || env.GITHUB_TOKEN;
  const owner = env.GITHUB_OWNER;
  const repo = env.GITHUB_REPO;
  const branch = env.GITHUB_REF || "main";

  if (!owner || !repo || !token) {
    Bot.sendMessage("❌ GitHub Environment Variables မပြည့်စုံပါ။");
    return;
  }

  // 4. GitHub Index ဖတ်ခြင်း
  const url =
    "https://raw.githubusercontent.com/" +
    encodeURIComponent(owner) + "/" +
    encodeURIComponent(repo) + "/" +
    encodeURIComponent(branch) +
    "/data/index_data.json";

  const response = await HTTP.get(url, {
    headers: {
      Authorization: "Bearer " + token,
      Accept: "application/json"
    },
    timeout: 15000
  });

  if (!response.ok) {
    Bot.sendMessage(
      "❌ Index ဖတ်မရပါ (HTTP " + response.status + ")"
    );
    return;
  }

  let indexData = response.data;

  if (typeof indexData === "string") {
    indexData = JSON.parse(indexData);
  }

  if (
    !indexData ||
    indexData.version !== "2.0" ||
    indexData.type !== "telegram_reference_index" ||
    !Array.isArray(indexData.items)
  ) {
    Bot.sendMessage("❌ Index Data Format မမှန်ပါ။");
    return;
  }

  // 5. Item ရှာခြင်း
  const item = indexData.items.find(
    x => String(x.item_id) === String(itemId)
  );

  if (!item) {
    Bot.sendMessage("❌ ဖိုင်ကို Index ထဲမှာ မတွေ့ပါ။");
    return;
  }

  // 6. Status စစ်ဆေးခြင်း
  if (item.status === "deleted") {
    Bot.sendMessage("❌ ဒီဖိုင်ကို ဖယ်ရှားထားပါတယ်။");
    return;
  }

  if (item.is_demo === true) {
    Bot.sendMessage("ℹ️ ဒီဖိုင်သည် Demo ဖြစ်သောကြောင့် ရယူ၍မရပါ။");
    return;
  }

  // 7. Access စစ်ဆေးခြင်း
  const adminId =
    env.AI_ADMIN_ID || env.SUPERADMIN_TELEGRAM_ID;

  const isAdmin =
    adminId &&
    String(callback.from.id) === String(adminId);

  if (!isAdmin && item.access_granted !== true) {
    Bot.sendMessage("❌ ဒီဖိုင်ကို ရယူရန် Access ခွင့်မရှိပါ။");
    return;
  }

  // 8. Telegram Source စစ်ဆေးခြင်း
  const sourceChatId = item.telegram_chat_id;
  const sourceMessageId = Number(item.telegram_message_id);

  if (!sourceChatId || !Number.isInteger(sourceMessageId)) {
    Bot.sendMessage("❌ Telegram Media Source မပြည့်စုံပါ။");
    return;
  }

  // 9. ဖိုင်ပေးပို့ခြင်း
  await Api.copyMessage({
    chat_id: callback.message.chat.id,
    from_chat_id: sourceChatId,
    message_id: sourceMessageId
  });

} catch (error) {
  Bot.sendMessage(
    "❌ Get File Error: " +
    String(error && error.message ? error.message : error)
  );
}
