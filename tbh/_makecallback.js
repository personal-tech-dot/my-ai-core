/**#command
id: 7908978890
name: /makecallback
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

const url = Webhook.getGlobalUrl("ai_result");
Bot.sendMessage(url);