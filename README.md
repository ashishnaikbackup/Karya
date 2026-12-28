# Karya

An agent that lives in this repository and grows a free study-tools website. No installs, no server.

## Set up (browser only)
1. **Get a free Gemini key** at https://aistudio.google.com/apikey. Do not add billing if you want to stay free.
2. **Save it:** Settings > Secrets and variables > Actions > New repository secret. Name it `GEMINI_API_KEY`.
3. **Allow pull requests:** Settings > Actions > General > Workflow permissions: choose "Read and write" and tick "Allow GitHub Actions to create and approve pull requests".
4. **Say hello:** Issues > New issue, type `/help`, submit. The reply takes about a minute.
5. **Site:** GitHub Pages serves it at https://ashishnaikbackup.github.io/Karya/. Keep the repo public. GitHub Pages does not allow sites run mainly as a business, so move to Cloudflare (`wrangler.jsonc` is ready) before adding ads or affiliate links.

## Using it
| You write in an issue | It does |
|---|---|
| anything | talks, remembers preferences, queues ideas |
| `/guide <topic>` | drafts a guide, checks it, opens a pull request |
| `/upgrade <what>` | proposes a change to its own code as a pull request |
| `/status` | shows recent work |

**Merge** publishes. **Close** rejects, and Karya records that lesson.

## Automatic
Daily at about 07:00 IST it reflects and notes ideas. Monday and Thursday it drafts a guide. Monday it posts a report.

## Safety
- Only the repository owner can trigger it.
- It never merges its own work, and cannot edit workflows or `agent/safety.py` through `/upgrade`.
- This repo is **public**: issues and `memory/` are visible to everyone. Never write private information or keys here.

## Earning
Nothing earns until people visit. After the site has steady visitors: apply for ads (most networks want your own domain, which costs money) or add clearly disclosed affiliate links, and update `site/privacy.html` first.

## Limits
Free model tiers have rate limits and change without notice. Change models with the `KARYA_MODELS` environment variable. Google may use free-tier prompts to improve its products.
