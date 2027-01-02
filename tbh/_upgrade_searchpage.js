/**#command
id: 5680918524
name: /upgrade_searchpage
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

/**#command
id: 9100102
name: searchpage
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

const callback = update && update.callback_query;
if (!callback || !user || !callback.message) return;
if (callback.message.chat.type !== "private" || String(callback.from.id) !== String(user.id)) {
  await Api.answerCallbackQuery({ callback_query_id: callback.id, text: "Private Chat မှာသာ အသုံးပြုနိုင်ပါတယ်။", show_alert: true });
  return;
}
const parts = String(callback.data || "").trim().split(/\s+/);
const requestedPage = Number(parts[1]);
if (!Number.isInteger(requestedPage) || requestedPage < 0) {
  await Api.answerCallbackQuery({ callback_query_id: callback.id, text: "Page မမှန်ကန်ပါ။" });
  return;
}
await Api.answerCallbackQuery({ callback_query_id: callback.id });
try {
  const state = await db.user.get("search_state", null);
  if (!state || !Array.isArray(state.ids) || !state.ids.length) {
    return Api.editMessageText({ chat_id: callback.message.chat.id, message_id: callback.message.message_id,
      text: "Search session သက်တမ်းကုန်သွားပါပြီ။ /search နဲ့ ပြန်ရှာပါ။" });
  }
  const owner = process.env.GITHUB_OWNER;
  const repo = process.env.GITHUB_REPO;
  const ref = process.env.GITHUB_REF || "main";
  const token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
  if (!owner || !repo || !token) throw new Error("GitHub configuration မပြည့်စုံပါ။");
  let index = null;
  try { index = await db.bot.get("telegram_reference_index_v2", null); } catch (_) {}
  if (!index || index.version !== "2.0" || index.type !== "telegram_reference_index" || !Array.isArray(index.items)) {
    const url = "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) +
      "/contents/data/index_data.json?ref=" + encodeURIComponent(ref);
    const response = await HTTP.get(url, { headers: { Authorization: "Bearer " + token,
      Accept: "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28" }, responseType: "text", timeout: 15000 });
    if (!response.ok) throw new Error("Index ဖတ်မရပါ (HTTP " + response.status + ")။");
    index = typeof response.data === "string" ? JSON.parse(response.data) : response.data;
    if (!index || index.version !== "2.0" || index.type !== "telegram_reference_index" || !Array.isArray(index.items)) throw new Error("Index format မကိုက်ညီပါ။");
    try { await db.bot.set("telegram_reference_index_v2", index, { ttl: 600 }); } catch (_) {}
  }
  const isAdmin = String(user.id) === String(process.env.AI_ADMIN_ID || "") || String(user.id) === String(process.env.SUPERADMIN_TELEGRAM_ID || "");
  const byId = new Map(index.items.map(item => [String(item.item_id), item]));
  const items = state.ids.map((id, stateIndex) => ({ item: byId.get(String(id)), stateIndex })).filter(row => row.item && row.item.status !== "deleted" && (isAdmin || row.item.access_granted === true));
  if (!items.length) return Api.editMessageText({ chat_id: callback.message.chat.id, message_id: callback.message.message_id,
    text: "❌ ဒီ Search Result တွေ မရရှိနိုင်တော့ပါ။ /search နဲ့ ပြန်ရှာပါ။" });
  const pageSize = 5;
  const totalPages = Math.max(1, Math.ceil(items.length / pageSize));
  const page = Math.min(requestedPage, totalPages - 1);
  const start = page * pageSize;
  const esc = value => String(value == null ? "" : value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\"/g, "&quot;");
  const clip = (value, limit) => { const s = String(value || "").replace(/\s+/g, " ").trim(); return s.length > limit ? s.slice(0, limit - 1) + "…" : s; };
  const keyboard = [];
  const lines = items.slice(start, start + pageSize).map((row, i) => {
    const item = row.item;
    const absoluteIndex = row.stateIndex;
    if (item.is_demo !== true && item.telegram_chat_id != null && item.telegram_message_id != null && item.access_granted === true) {
      keyboard.push([{ text: "📥 Get File · " + (absoluteIndex + 1), callback_data: "getfile " + absoluteIndex }]);
    }
    const demo = item.is_demo === true ? "\n   <i>Demo item — media delivery မရနိုင်ပါ</i>" : "";
    return "<b>" + (absoluteIndex + 1) + ". " + esc(clip(item.title || item.item_id, 100)) + "</b>\n   <code>" +
      esc(item.item_id) + "</code> · " + esc(item.file_type || "Unknown") + "\n   " +
      esc(clip(item.description || item.category || "Description မရှိပါ။", 170)) + demo;
  });
  const nav = [];
  if (page > 0) nav.push({ text: "◀ Previous", callback_data: "searchpage " + (page - 1) });
  if (page < totalPages - 1) nav.push({ text: "Next ▶", callback_data: "searchpage " + (page + 1) });
  if (nav.length) keyboard.push(nav);
  const text = "<b>🔎 Search Results</b>\nKeyword: <code>" + esc(state.query || "") + "</code>\nFound: <b>" +
    items.length + "</b> · Page <b>" + (page + 1) + "/" + totalPages + "</b>\n\n" + lines.join("\n\n") +
    "\n\n<i>📥 ခလုတ်ကိုနှိပ်ပြီး ဖိုင်ရယူပါ။</i>";
  return Api.editMessageText({ chat_id: callback.message.chat.id, message_id: callback.message.message_id,
    text, parse_mode: "HTML", reply_markup: keyboard.length ? { inline_keyboard: keyboard } : undefined });
} catch (error) {
  return Api.editMessageText({ chat_id: callback.message.chat.id, message_id: callback.message.message_id,
    text: "Search page error: " + String(error.message || error).slice(0, 220) });
}
