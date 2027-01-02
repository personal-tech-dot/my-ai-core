/**#command
id: 4
name: /app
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

const webAppUrl = process.env.WEBAPP_URL || ("https://" + (process.env.GITHUB_OWNER || "") + ".github.io/" + (process.env.GITHUB_REPO || "") + "/webapp/");
Bot.sendMessage("<b>OmniFind Media Hub</b>\nMiniApp ကို အောက်ပါခလုတ်မှ ဖွင့်နိုင်ပါသည်။", {
  reply_markup: {
    inline_keyboard: [[
      { text: "🚀 Open MiniApp", web_app: { url: webAppUrl } }
    ]]
  }
});
