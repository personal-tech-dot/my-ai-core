/**#command
id: 5080728923
name: /search_ backup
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
id: 7328491556
name: /search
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

const query = String(params || (options && options.query) || "").trim().normalize("NFKC").toLowerCase();
if (!query) return Bot.sendMessage("အသုံးပြုပုံ: /search ရှာဖွေလိုသော စကားလုံး");
if (!chat || chat.type !== "private" || !user || String(chat.id) !== String(user.id)) {
  return Bot.sendMessage("Search ကို Bot ရဲ့ Private Chat မှာ အသုံးပြုပါ။");
}

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("GitHub configuration မပြည့်စုံပါ။ Admin ကို ဆက်သွယ်ပါ။");

const isAdmin = String(user.id) === String(process.env.AI_ADMIN_ID || "") ||
  String(user.id) === String(process.env.SUPERADMIN_TELEGRAM_ID || "");
const validIndex = value => value && value.version === "2.0" &&
  value.type === "telegram_reference_index" && Array.isArray(value.items);

async function loadIndex() {
  try {
    const cached = await db.bot.get("telegram_reference_index_v2", null);
    if (validIndex(cached)) return cached;
  } catch (_) {}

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
  if (response.status === 404) throw new Error("GitHub မှာ data/index_data.json မတွေ့ပါ။");
  if (!response.ok) throw new Error("Index ဖတ်မရပါ (HTTP " + response.status + ")။");

  const index = typeof response.data === "string" ? JSON.parse(response.data) : response.data;
  if (!validIndex(index)) throw new Error("Index format မကိုက်ညီပါ။ telegram_reference_index v2.0 ကို စစ်ဆေးပါ။");
  try { await db.bot.set("telegram_reference_index_v2", index, { ttl: 600 }); } catch (_) {}
  return index;
}

const esc = value => String(value == null ? "" : value)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;");
const clip = (value, limit) => {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  return text.length > limit ? text.slice(0, limit - 1) + "…" : text;
};

function renderPage(items, page, queryText) {
  const pageSize = 5;
  const totalPages = Math.max(1, Math.ceil(items.length / pageSize));
  const safePage = Math.min(Math.max(0, page), totalPages - 1);
  const start = safePage * pageSize;
  const visible = items.slice(start, start + pageSize);
  const lines = [];
  const keyboard = [];
  visible.forEach((item, index) => {
    const title = esc(clip(item.title || item.item_id || "Untitled", 100));
    const description = esc(clip(item.description || item.category || "Description မရှိပါ။", 170));
    const type = esc(item.file_type || "Unknown");
    const demo = item.is_demo === true ? "\n   <i>Demo item — media delivery မရနိုင်ပါ</i>" : "";
    lines.push("<b>" + (start + index + 1) + ". " + title + "</b>\n   <code>" + esc(item.item_id) + "</code> · " + type +
      "\n   " + description + demo);
    if (item.is_demo !== true && item.telegram_chat_id != null && item.telegram_message_id != null &&
        item.status !== "deleted" && item.access_granted === true) {
      keyboard.push([{ text: "📥 Get File · " + (start + index + 1), callback_data: "getfile " + (start + index) }]);
    }
  });
  const nav = [];
  if (safePage > 0) nav.push({ text: "◀ Previous", callback_data: "searchpage " + (safePage - 1) });
  if (safePage < totalPages - 1) nav.push({ text: "Next ▶", callback_data: "searchpage " + (safePage + 1) });
  if (nav.length) keyboard.push(nav);
  const text = "<b>🔎 Search Results</b>\nKeyword: <code>" + esc(queryText) + "</code>\nFound: <b>" +
    items.length + "</b> · Page <b>" + (safePage + 1) + "/" + totalPages + "</b>\n\n" +
    lines.join("\n\n") + "\n\n<i>📥 ခလုတ်ကိုနှိပ်ပြီး ဖိုင်ရယူပါ။ Demo သို့မဟုတ် Media မချိတ်ထားသော item များတွင် ခလုတ်မပေါ်ပါ။</i>";
  return { text, reply_markup: keyboard.length ? { inline_keyboard: keyboard } : undefined, page: safePage };
}

try {
  const index = await loadIndex();
  const terms = query.split(/\s+/).filter(Boolean);
  const aliasScores = new Map();
  for (const [aliasValue, rawIds] of Object.entries(index.aliases || {})) {
    const alias = String(aliasValue).normalize("NFKC").toLowerCase();
    let score = alias === query ? 95 : (alias.includes(query) ? 90 : (terms.some(term => alias.includes(term)) ? 65 : 0));
    if (!score) continue;
    for (const id of (Array.isArray(rawIds) ? rawIds : [rawIds])) {
      const key = String(id);
      aliasScores.set(key, Math.max(aliasScores.get(key) || 0, score));
    }
  }

  const seenIds = new Set();
  const uniqueItems = index.items.filter(item => {
    if (!item || item.item_id === undefined || item.item_id === null) return false;
    const id = String(item.item_id);
    if (seenIds.has(id)) return false;
    seenIds.add(id);
    return true;
  });
  const ranked = uniqueItems.map(item => {
    const title = String(item.title || "").normalize("NFKC").toLowerCase();
    const description = String(item.description || "").normalize("NFKC").toLowerCase();
    const category = String(item.category || "").normalize("NFKC").toLowerCase();
    const fileName = String(item.file_name || "").normalize("NFKC").toLowerCase();
    const tags = (Array.isArray(item.tags) ? item.tags : []).map(tag => String(tag).normalize("NFKC").toLowerCase());
    const allText = [String(item.item_id || "").toLowerCase(), title, description, category, fileName, ...tags].join(" ");
    let score = aliasScores.get(String(item.item_id)) || 0;
    if (title === query) score = Math.max(score, 100);
    else if (title.includes(query)) score = Math.max(score, 85);
    if (tags.some(tag => tag === query)) score = Math.max(score, 75);
    else if (tags.some(tag => tag.includes(query))) score = Math.max(score, 70);
    if (category === query || category.includes(query)) score = Math.max(score, 60);
    if (description.includes(query) || fileName.includes(query)) score = Math.max(score, 40);
    const matchedTerms = terms.filter(term => allText.includes(term)).length;
    if (matchedTerms) score = Math.max(score, 20 + Math.round(20 * matchedTerms / terms.length));
    return { item, score };
  }).filter(entry => entry.score > 0 && entry.item && entry.item.status !== "deleted" &&
    (isAdmin || entry.item.access_granted === true))
    .sort((a, b) => b.score - a.score || String(a.item.title || "").localeCompare(String(b.item.title || "")))
    .slice(0, 100);

  if (!ranked.length) {
    try {
      const oldHistory = await db.user.get("search_history", []);
      const history = Array.isArray(oldHistory) ? oldHistory : [];
      history.push({ query, at: Date.now() });
      await db.user.set("search_history", history.slice(-20), { ttl: 7776000 });
    } catch (_) {}
    return Bot.sendMessage("❌ ကိုက်ညီတဲ့ Access ခွင့်ပြုထားသော Result မတွေ့ပါ။\nစာလုံးပေါင်းစစ်ပြီး Keyword တိုတိုနဲ့ ထပ်ရှာကြည့်ပါ။");
  }

  const ids = ranked.map(entry => String(entry.item.item_id));
  const saved = await db.user.set("search_state", { query, ids, created_at: Date.now() }, { ttl: 3600 });
  if (saved && saved.ok === false) return Bot.sendMessage("Search Result သိမ်းဆည်းမရပါ။ နောက်တစ်ကြိမ် ထပ်ရှာကြည့်ပါ။");
  try {
    const oldHistory = await db.user.get("search_history", []);
    const history = Array.isArray(oldHistory) ? oldHistory : [];
    history.push({ query, at: Date.now() });
    await db.user.set("search_history", history.slice(-20), { ttl: 7776000 });
  } catch (_) {}

  const page = renderPage(ranked.map(entry => entry.item), 0, query);
  return Api.sendMessage({ text: page.text, parse_mode: "HTML", reply_markup: page.reply_markup });
} catch (error) {
  return Bot.sendMessage("Search error: " + String(error.message || error).slice(0, 250));
}
