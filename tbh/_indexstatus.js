/**#command
id: 910010
name: /indexstatus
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

const owner=process.env.GITHUB_OWNER, repo=process.env.GITHUB_REPO;
const ref=process.env.GITHUB_REF||"main", token=process.env.GH_TOKEN||process.env.GITHUB_TOKEN;
if(!owner||!repo||!token) return Bot.sendMessage("GitHub configuration is missing.");
const url="https://api.github.com/repos/"+encodeURIComponent(owner)+"/"+encodeURIComponent(repo)+"/contents/data/index_data.json?ref="+encodeURIComponent(ref);
try {
 const r=await HTTP.get(url,{headers:{Authorization:"Bearer "+token,Accept:"application/vnd.github.raw+json","X-GitHub-Api-Version":"2022-11-28"},responseType:"text",timeout:15000});
 if(r.status===404) return Bot.sendMessage("data/index_data.json မတွေ့ပါ။");
 if(!r.ok) return Bot.sendMessage("Index status မရနိုင်ပါ (HTTP "+r.status+")။");
 const d=typeof r.data==="string"?JSON.parse(r.data):r.data;
 if(!d||d.version!=="2.0"||d.type!=="telegram_reference_index"||!Array.isArray(d.items)) return Bot.sendMessage("Index schema မကိုက်ညီပါ။");
 const active=d.items.filter(x=>x.status!=="deleted");
 return Bot.sendMessage("<b>GitHub Index Status</b>\nVersion: <code>"+d.version+"</code>\nItems: <code>"+active.length+"</code>\nAliases: <code>"+Object.keys(d.aliases||{}).length+"</code>\nBranch: <code>"+ref+"</code>\nSource: <code>data/index_data.json</code>");
} catch(e){return Bot.sendMessage("Index status error: "+String(e).slice(0,250));}
