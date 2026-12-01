# my-ai-core

My AI Core
Private GitHub repository scaffold for a TeleBotHost (TBL) Telegram AI bot.
Architecture
• TeleBotHost: Telegram interface, direct command router, lightweight execution, per-user state.
• Private GitHub repository: AI instructions, configuration, knowledge files, tool registry and computation source.
• GitHub Actions: on-demand, allowlisted computation jobs.
• AI provider: language understanding and generation (configured separately; requires an active provider account/credits).
GitHub Actions is a job runner, not a continuously running AI server. The workflow in this repository performs only bounded, allowlisted computations.
Repository layout
brain/
  config.json
  system.md
  knowledge-index.json
knowledge/
  general.json
  science.json
  technology.json
computation/
  tool-registry.json
  operations.json
scripts/
  compute.mjs
schemas/
  compute-request.schema.json
  compute-result.schema.json
.github/workflows/
  compute.yml
tbh/
  ghstatus.tbl.js
  compute.tbl.js
  compute-result.tbl.js
  ai-router-notes.md
1. Create the private repository
Create a private GitHub repository named  my-ai-core . Upload/push all files from this folder to its default branch, assumed below to be  main .
Do not put API keys, Telegram tokens, personal data, or private user conversations in this repository.
2. Configure GitHub Actions
The workflow uses the repository's built-in  GITHUB_TOKEN  to commit computation results. In GitHub:
1. Open Settings → Actions → General.
2. Under Workflow permissions, select Read and write permissions.
3. Save.
4. Ensure  .github/workflows/compute.yml  is on the default branch.
The workflow is manually triggered through  workflow_dispatch .
3. Create a fine-grained GitHub token for TeleBotHost
Create a fine-grained personal access token limited to this repository only:
• Repository access:  Only select repositories  →  my-ai-core 
• Repository permissions:
• Actions: Read and write
• Contents: Read-only
Store it in TeleBotHost environment variables (never in source code):
GITHUB_TOKEN=github_pat_...
GITHUB_OWNER=YOUR_GITHUB_USERNAME_OR_ORG
GITHUB_REPO=my-ai-core
GITHUB_REF=main
 GITHUB_TOKEN  here is the fine-grained PAT used by TBL to dispatch jobs and read repository data. It is different from the workflow's automatic  GITHUB_TOKEN .
4. Add TBL commands
Create these commands in TeleBotHost and paste the matching file from  tbh/  into each command's Logic field:
•  /ghstatus  →  tbh/ghstatus.tbl.js 
•  /compute  →  tbh/compute.tbl.js 
•  /compute_result  →  tbh/compute-result.tbl.js 
These scripts use TBL documented globals  HTTP ,  Bot ,  db ,  user , and  params . They use asynchronous  HTTP.get/post  and  db.user.get/set .
The AI command router should remain separate. Direct commands are matched first; normal text can then be passed to the AI. Do not route  /compute  into the AI fallback.
5. Test computation
Examples:
/ghstatus
/compute sum 12, 30, 8
/compute mean 10, 20, 30
/compute sort_numbers 8, 1, 5
/compute text_stats Hello from my AI
/compute_result
 /compute  dispatches a job and stores its request ID and workflow run ID for the current user.  /compute_result  checks the workflow run; when complete, it reads  runtime/results/<request_id>.json .
Supported operations
•  sum : add a list of numbers
•  mean : arithmetic mean
•  sort_numbers : sort a list of numbers ascending
•  text_stats : character, word and line counts
No arbitrary code execution, shell commands,  eval , or user-supplied scripts are allowed.
AI knowledge retrieval
TBL can fetch private repository files through the GitHub Contents API using the same token. For private repositories, do not use  raw.githubusercontent.com  without authentication. Prefer:
GET https://api.github.com/repos/OWNER/REPO/contents/brain/config.json?ref=main
Accept: application/vnd.github.raw+json
Authorization: Bearer GITHUB_TOKEN
X-GitHub-Api-Version: 2022-11-28
The private GitHub repository should be treated as configuration/knowledge storage, not as a source of executable code to dynamically evaluate.
Important limits and security
• GitHub Actions jobs are asynchronous. Do not keep a Telegram command waiting for the entire job; dispatch first, check later.
• The result file is committed to the private repository. The workflow serializes compute jobs and prunes old result files.
• Do not send secrets, passwords, access tokens, sensitive personal information, or private conversation histories as computation payloads.
• Restrict repository collaborators. Anyone with write access may change the AI instructions and workflow.
• Keep the AI provider key in TeleBotHost environment variables, not GitHub files.
• Check your GitHub Actions usage limits and billing policy.
