/**#command
id: 4804104179
name: /ghurl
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

const url = Webhook.getGlobalUrl("ghcallback");

Bot.sendMessage(
  "GitHub Callback URL:\n" + url
)