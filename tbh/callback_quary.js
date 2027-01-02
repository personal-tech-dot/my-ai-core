/**#command
id: 5688911395
name: callback_quary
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

Bot.sendMessage(
  "GETFILE TEST\n" +
  "Callback: " + Boolean(callback) + "\n" +
  "Data: " + String(callback && callback.data || "မရရှိပါ")
);
