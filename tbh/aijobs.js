// Command: /aijobs
const all = await db.bot.getAll({ offset: 0, limit: 500 });
const mine = Object.entries(all || {})
  .filter(([k, v]) => k.startsWith("ai:job:") && v && String(v.user_id) === String(user.id))
  .sort((a, b) => Number(b[1].created_at || 0) - Number(a[1].created_at || 0))
  .slice(0, 10);
if (!mine.length) return Bot.sendMessage("You have no recent AI jobs.");
Bot.sendMessage("Your recent AI jobs:\n" + mine.map(([k, j]) => j.job_id + " — " + j.status).join("\n"));
