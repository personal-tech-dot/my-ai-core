// TeleBotHost command: /ai
// A deterministic assistant that needs no generative AI provider or API key.
// Supports greetings/help, basic arithmetic, and Wikipedia search with extractive answers.
// It does not generate open-ended text like a language model.

const prompt = String((options && options.prompt) || params || "").trim();
if (!prompt) {
  return Bot.sendMessage("Ask a question, for example: /ai What is photosynthesis? Or try: /ai calculate 12 * 8");
}
if (prompt.length > 1000) {
  return Bot.sendMessage("That message is too long. Please keep it under 1,000 characters.");
}

const lower = prompt.toLowerCase();
if (/^(hi|hello|hey|good morning|good afternoon|good evening)[!. ]*$/.test(lower)) {
  return Bot.sendMessage("Hello! I can answer simple arithmetic questions and look up factual topics on Wikipedia. Try /ai What are solar panels?");
}
if (/^(help|what can you do|\/help)[?.! ]*$/.test(lower)) {
  return Bot.sendMessage("I can do basic arithmetic and look up factual topics on Wikipedia, then summarize the retrieved text. I do not use a generative AI model, so I can't reliably handle open-ended conversation. Try /ai What is photosynthesis? or /ai calculate 12 * 8.");
}

// A small arithmetic handler, deliberately limited to one binary operation. No eval or dynamic code.
const mathText = lower.replace(/^.*?\b(?:calculate|compute|what is)\s+/i, "").replace(/[?=]/g, "").trim();
const mathMatch = mathText.match(/^(-?\d+(?:\.\d+)?)\s*([+*/-])\s*(-?\d+(?:\.\d+)?)$/);
if (mathMatch) {
  const left = Number(mathMatch[1]);
  const operator = mathMatch[2];
  const right = Number(mathMatch[3]);
  let value;
  if (operator === "+") value = left + right;
  else if (operator === "-") value = left - right;
  else if (operator === "*") value = left * right;
  else if (right === 0) return Bot.sendMessage("Division by zero is undefined.");
  else value = left / right;
  if (!Number.isFinite(value)) return Bot.sendMessage("That calculation is outside the supported range.");
  return Bot.sendMessage(String(value));
}

// Remove common conversational words so the search focuses on the subject.
const terms = lower
  .replace(/https?:\/\/\S+/g, " ")
  .replace(/[^\p{L}\p{N}\s-]/gu, " ")
  .split(/\s+/)
  .filter((word) => word.length > 2 && !["the", "and", "for", "what", "how", "why", "when", "where", "who", "are", "was", "were", "does", "did", "can", "could", "would", "should", "tell", "about", "explain", "describe", "please", "with", "from", "that", "this", "into"].includes(word));
const query = terms.join(" ").trim();
if (!query) {
  return Bot.sendMessage("Please ask a factual question or try a calculation, such as /ai calculate 12 * 8.");
}

// Query only Wikipedia's public API; no user-supplied hostnames or arbitrary URLs are fetched here.
let searchResponse;
try {
  const searchUrl = "https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&utf8=1&srlimit=1&srsearch=" + encodeURIComponent(query);
  searchResponse = await HTTP.get(searchUrl, { headers: { Accept: "application/json" }, timeout: 15000 });
} catch (error) {
  return Bot.sendMessage("I couldn't reach Wikipedia right now. Please try again later.");
}
if (!searchResponse || !searchResponse.ok) {
  return Bot.sendMessage("Wikipedia search is temporarily unavailable" + (searchResponse && searchResponse.status ? " (HTTP " + searchResponse.status + ")" : "") + ". Please try again later.");
}

let searchData = searchResponse.data;
if (typeof searchData === "string") {
  try { searchData = JSON.parse(searchData); }
  catch (error) { return Bot.sendMessage("Wikipedia returned an unreadable search response."); }
}
const result = searchData && searchData.query && Array.isArray(searchData.query.search) ? searchData.query.search[0] : null;
if (!result || !result.pageid) {
  return Bot.sendMessage("I couldn't find a matching Wikipedia article. Try a more specific topic, or use /read with a public webpage URL.");
}

let pageResponse;
try {
  const pageUrl = "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exsectionformat=plain&format=json&pageids=" + encodeURIComponent(String(result.pageid));
  pageResponse = await HTTP.get(pageUrl, { headers: { Accept: "application/json" }, timeout: 15000 });
} catch (error) {
  return Bot.sendMessage("I found an article but couldn't load it right now. Please try again later.");
}
if (!pageResponse || !pageResponse.ok) {
  return Bot.sendMessage("I found an article but couldn't load it right now. Please try again later.");
}
let pageData = pageResponse.data;
if (typeof pageData === "string") {
  try { pageData = JSON.parse(pageData); }
  catch (error) { return Bot.sendMessage("Wikipedia returned an unreadable article response."); }
}
const pages = pageData && pageData.query && pageData.query.pages;
const page = pages && pages[String(result.pageid)];
const extract = page && typeof page.extract === "string" ? page.extract.trim() : "";
if (!extract) {
  return Bot.sendMessage("I found the article “" + result.title + "” but it has no readable summary.");
}

// Extractive summary: choose a few source sentences with the most query-term matches.
const sentences = extract.replace(/\s+/g, " ").match(/[^.!?]+[.!?]+|[^.!?]+$/g) || [];
const scored = sentences
  .map((sentence, index) => {
    const normalized = sentence.toLowerCase();
    const score = terms.reduce((total, term) => total + (normalized.includes(term) ? 1 : 0), 0);
    return { sentence: sentence.trim(), index, score };
  })
  .filter((item) => item.sentence.length > 35)
  .sort((a, b) => b.score - a.score || a.index - b.index)
  .slice(0, 3)
  .sort((a, b) => a.index - b.index);
const summary = (scored.length ? scored.map((item) => item.sentence).join(" ") : extract.slice(0, 1100)).slice(0, 2300);
const title = page.title || result.title;
const articleUrl = "https://en.wikipedia.org/?curid=" + encodeURIComponent(String(result.pageid));
Bot.sendMessage(title + " — Wikipedia\n\n" + summary + "\n\nSource: " + articleUrl);
