/**#command
id: 105601959
name: /handle_callback_query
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

const callbackQuery = update?.callback_query;
if (!callbackQuery) return;

const rawData = String((typeof data !== "undefined" && data) || callbackQuery.data || "").trim();
const match = rawData.match(/^(getfile|searchpage)_(\d+)$/);
if (!match) return;

const action = match[1];
const num = Number(match[2]);

const callbackId = callbackQuery.id;
const chatId = callbackQuery.message?.chat?.id;
const messageId = callbackQuery.message?.message_id;

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;

const isAdmin = String(user.id) === String(process.env.AI_ADMIN_ID || "") ||
  String(user.id) === String(process.env.SUPERADMIN_TELEGRAM_ID || "");
const validIndex = value => value && value.version === "2.0" &&
  value.type === "telegram_reference_index" && Array.isArray(value.items);

const esc = value => String(value == null ? "" : value)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;");
const clip = (value, limit) => {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  return text.length > limit ? text.slice(0, limit - 1) + "…" : text;
};

async function answerCb(text, showAlert = false) {
  try {
    await Api.answerCallbackQuery({
      callback_query_id: callbackId,
      text: String(text || "").slice(0, 200),
      show_alert: showAlert
    });
  } catch (_) {}
}

async function loadIndex() {
  try {
    const cached = await db.bot.get("telegram_reference_index_v2", null);
    if (validIndex(cached)) return cached;
  } catch (_) {}

  if (!owner || !repo || !token) throw new Error("GitHub configuration မပြည့်စုံပါ။");

  const url = "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" +
    encodeURIComponent(repo) + "/contents/data/index_data.json?ref=" + encodeURIComponent(ref);
  const response = await HTTP.get(url, {
    headers: {
      Authorization: "Bearer " + token,
      Accept: "application/vnd.github.raw+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    responseType: "text",
    timeout: 15000
  });
  if (!response.ok) throw new Error("Index ဖတ်မရပါ (HTTP " + response.status + ")။");

  const index = typeof response.data === "string" ? JSON.parse(response.data) : response.data;
  if (!validIndex(index)) throw new Error("Index format မကိုက်ညီပါ။");
  try { await db.bot.set("telegram_reference_index_v2", index, { ttl: 600 }); } catch (_) {}
  return index;
}

function renderPage(items, page, queryText) {
  const pageSize = 5;
  const totalPages = Math.max(1, Math.ceil(items.length / pageSize));
  const safePage = Math.min(Math.max(0, page), totalPages - 1);
  const start = safePage * pageSize;
  const visible = items.slice(start, start + pageSize);
  const lines = [];
  const keyboard = [];

  visible.forEach((item, index) => {
    const absIndex = start + index;
    const title = esc(clip(item.title || item.item_id || "Untitled", 100));
    const description = esc(clip(item.description || item.category || "Description မရှိပါ။", 170));
    const type = esc(item.file_type || "Unknown");
    const demo = item.is_demo === true ? "\n   <i>Demo item — media delivery မရနိုင်ပါ</i>" : "";
    lines.push("<b>" + (absIndex + 1) + ". " + title + "</b>\n   <code>" + esc(item.item_id) + "</code> · " + type +
      "\n   " + description + demo);
    if (item.is_demo !== true && item.telegram_chat_id != null && item.telegram_message_id != null &&
        item.status !== "deleted" && (isAdmin || item.access_granted === true)) {
      keyboard.push([{ text: "📥 Get File · " + (absIndex + 1), callback_data: "getfile_" + absIndex }]);
    }
  });

  const nav = [];
  if (safePage > 0) nav.push({ text: "◀ Previous", callback_data: "searchpage_" + (safePage - 1) });
  if (safePage < totalPages - 1) nav.push({ text: "Next ▶", callback_data: "searchpage_" + (safePage + 1) });
  if (nav.length) keyboard.push(nav);

  const text = "<b>🔎 Search Results</b>\nKeyword: <code>" + esc(queryText) + "</code>\nFound: <b>" +
    items.length + "</b> · Page <b>" + (safePage + 1) + "/" + totalPages + "</b>\n\n" +
    lines.join("\n\n") + "\n\n<i>📥 ခလုတ်ကိုနှိပ်ပြီး ဖိုင်ရယူပါ။ Demo သို့မဟုတ် Media မချိတ်ထားသော item များတွင် ခလုတ်မပေါ်ပါ။</i>";
  return { text, reply_markup: keyboard.length ? { inline_keyboard: keyboard } : undefined };
}

try {
  const state = await db.user.get("search_state", null);
  if (!state || !Array.isArray(state.ids) || !state.ids.length) {
    return await answerCb("Search session ကုန်သွားပါပြီ။ /search ထပ်လုပ်ပါ။", true);
  }

  const index = await loadIndex();
  const itemMap = new Map();
  for (const item of index.items) {
    if (item && item.item_id != null && !itemMap.has(String(item.item_id))) {
      itemMap.set(String(item.item_id), item);
    }
  }

  if (action === "searchpage") {
    const items = state.ids.map(id => itemMap.get(String(id))).filter(Boolean);
    const rendered = renderPage(items, num, state.query || "");
    await Api.editMessageText({
      chat_id: chatId,
      message_id: messageId,
      text: rendered.text,
      parse_mode: "HTML",
      reply_markup: rendered.reply_markup
    });
    return await answerCb("Page " + (num + 1));
  }

  if (action === "getfile") {
    if (num < 0 || num >= state.ids.length) {
      return await answerCb("Item index မတွေ့ပါ။", true);
    }
    const itemId = String(state.ids[num]);
    const item = itemMap.get(itemId);
    if (!item) return await answerCb("Index ထဲမှာ item မရှိတော့ပါ။", true);
    if (item.is_demo === true) return await answerCb("Demo item ဖြစ်လို့ ဖိုင်ပို့မရပါ။", true);
    if (item.status === "deleted") return await answerCb("ဖျက်ပြီးသား item ဖြစ်ပါတယ်။", true);
    if (!isAdmin && item.access_granted !== true) {
      return await answerCb("Access ခွင့်မပြုထားပါ။", true);
    }
    if (item.telegram_chat_id == null || item.telegram_message_id == null) {
      return await answerCb("Media message ချိတ်မထားပါ။", true);
    }

    await Api.copyMessage({
      chat_id: chatId,
      from_chat_id: item.telegram_chat_id,
      message_id: Number(item.telegram_message_id)
    });
    return await answerCb("ဖိုင်ပို့လိုက်ပါပြီ။");
  }
} catch (error) {
  await answerCb("Error: " + String(error.message || error).slice(0, 120), true);
}