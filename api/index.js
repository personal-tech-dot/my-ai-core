
export default async function handler(req, res) {
  try {
    const token = process.env.GITHUB_TOKEN;
    const owner = process.env.GITHUB_OWNER;
    const repo = process.env.GITHUB_REPO;
    const branch = process.env.GITHUB_BRANCH || "main";

    if (!token || !owner || !repo) {
      return res.status(500).json({
        error: "GitHub configuration missing"
      });
    }

    const url =
      `https://api.github.com/repos/${owner}/${repo}/contents/data/index_data.json?ref=${branch}`;

    const response = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
      }
    });

    if (!response.ok) {
      return res.status(response.status).json({
        error: "Failed to read GitHub index",
        status: response.status
      });
    }

    const file = await response.json();
    const content = Buffer.from(
      file.content,
      "base64"
    ).toString("utf8");

    const data = JSON.parse(content);

    res.setHeader("Cache-Control", "no-store");
    return res.status(200).json(data);

  } catch (error) {
    return res.status(500).json({
      error: error.message
    });
  }
}
