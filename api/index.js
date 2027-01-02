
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

    const headers = {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    };
    const readJson = async (path) => {
      const response = await fetch(
        `https://api.github.com/repos/${owner}/${repo}/contents/${path}?ref=${encodeURIComponent(branch)}`,
        { headers }
      );
      if (!response.ok) return null;
      const file = await response.json();
      return JSON.parse(Buffer.from(file.content, "base64").toString("utf8"));
    };

    const metadata = await readJson("index/metadata.json");
    const indexDoc = await readJson("index/index.json");
    const filesDoc = await readJson("index/files.json");
    const tagsDoc = await readJson("tags/tags.json");
    const categoriesDoc = await readJson("tags/categories.json");
    const aliasesDoc = await readJson("tags/aliases.json");

    let data;
    if (metadata && indexDoc && filesDoc) {
      const files = new Map(
        (filesDoc.files || []).map((entry) => [entry.item_id, entry])
      );
      const tags = tagsDoc && tagsDoc.tags ? tagsDoc.tags : {};
      const categories = categoriesDoc && categoriesDoc.categories ? categoriesDoc.categories : {};
      const aliases = aliasesDoc && aliasesDoc.aliases ? aliasesDoc.aliases : {};
      data = {
        version: metadata.version,
        type: metadata.type,
        aliases,
        items: (indexDoc.items || []).map((base) => {
          const file = files.get(base.item_id) || {};
          return {
            ...base,
            category: categories[base.item_id] || "",
            file_name: file.file_name || "",
            file_type: file.file_type || "",
            thumbnail: file.thumbnail || "",
            tags: tags[base.item_id] || []
          };
        })
      };
    } else {
      data = await readJson("data/index_data.json");
      if (!data) {
        return res.status(500).json({
          error: "Failed to read GitHub index"
        });
      }
    }

    res.setHeader("Cache-Control", "no-store");
    return res.status(200).json(data);

  } catch (error) {
    return res.status(500).json({
      error: error.message
    });
  }
}
