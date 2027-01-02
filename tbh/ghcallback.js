/**#command
id: 869060582
name: ghcallback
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

const data = request.body || {};

if (request.method !== "POST") {
  return res.status(405).json({
    ok: false,
    error: "POST required"
  });
}

if (!data.job_id || !data.chat_id || !data.response) {
  return res.status(400).json({
    ok: false,
    error: "Missing callback data"
  });
}

try {
  await Api.sendMessage({
    chat_id: data.chat_id,
    text: data.response.slice(0, 4000)
  });

  return res.json({
    ok: true,
    job_id: data.job_id,
    delivered: true
  });

} catch (error) {
  return res.status(500).json({
    ok: false,
    error: String(error)
  });
}
