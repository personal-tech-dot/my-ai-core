/**#command
id: 12
name: /logs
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

const adminId = process.env.SUPERADMIN_TELEGRAM_ID || process.env.AI_ADMIN_ID || "";
if (!adminId || String(user.id) !== String(adminId)) return Bot.sendMessage("Unauthorized: Admin only.");
Bot.sendMessage("Recent audit logs are stored in GitHub repository under <code>data/transactions.json</code> and <code>data/archives/</code>.");
