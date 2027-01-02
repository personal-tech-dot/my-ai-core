/**#command
id: 9435150268
name: /test_command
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

// COMMAND 1

Api.sendMessage({
  chat_id: chat.id,
  text: "ရွေးချယ်စရာတစ်ခုကို နှိပ်ပါ။",
  reply_markup: {
    inline_keyboard: [
      [
        { text: "Inline 1", callback_data: "select:data1" },
        { text: "Inline 2", callback_data: "select:data2" },
        { text: "Inline 3", callback_data: "select:data3" }
      ]
    ]
  }
});