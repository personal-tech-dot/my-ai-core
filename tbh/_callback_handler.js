/**#command
id: 5947744783
name: /callback_handler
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

// INLINE CALLBACK HANDLER

const callback = update && update.callback_query;
if (!callback) return;

const data = String(callback.data || "");

if (data === "select:data1") {
  Api.answerCallbackQuery({
    callback_query_id: callback.id,
    text: "Data 1 ရွေးချယ်ပြီးပါပြီ"
  });

  Api.sendMessage({
    chat_id: callback.message.chat.id,
    text: "Reply 1"
  });
}