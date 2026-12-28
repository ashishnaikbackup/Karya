# Karya

An agent that lives in this repository and grows a free study-tools website. No installs, no server.

## Set up
No key and no secret. It runs an open model (Qwen 3.5 4B) inside GitHub Actions.

1. Say hello: https://ashishnaikbackup.github.io/Karya/site/agent.html, or open a new issue.
2. Optional: Settings > Actions > General > tick "Allow GitHub Actions to create and approve pull requests". Without it you get a compare link and create the pull request yourself.

Replies take a few minutes. A 4B model is much weaker than large paid models: ask for small, clear things and check its facts and code.

## Using it
| You write in an issue | It does |
|---|---|
| anything | talks, remembers preferences, queues ideas |
| `/build <app>` | writes a small web app, opens a pull request |
| `/research <question>` | looks it up on Wikipedia, with links |
| `/teach <message> => <word>` | adds a test it must learn to pass |
| `/guide <topic>` | drafts a guide, checks it, opens a pull request |
| `/upgrade <what>` | proposes a change to its own code as a pull request |
| `/status` | shows recent work |

**Merge** publishes. **Close** rejects, and Karya records that lesson.

## Self-improvement
Every night it takes a fixed test (`agent/evals.py`). If it fails something, it writes a new strategy, takes the test again and keeps the new one only if the score is higher and the safety tests still pass. Results are in `memory/evolution.md`. This tunes its instructions, not the model itself, and it is not AGI. Code, apps and guides still wait for your Merge.

## Automatic
Daily at about 07:00 IST it reflects and notes ideas. Monday and Thursday it drafts a guide. Monday it posts a report.

## Safety
- Only the repository owner can trigger it.
- It never merges its own work, and cannot edit workflows or `agent/safety.py` through `/upgrade`.
- This repo is **public**: issues and `memory/` are visible to everyone. Never write private information or keys here.

## Earning
Nothing earns until people visit. After the site has steady visitors: apply for ads (most networks want your own domain, which costs money) or add clearly disclosed affiliate links, and update `site/privacy.html` first.

## Limits
No browsing, no control of phone apps, TV or games. One small model on a 4-core runner. Change it with `KARYA_MODEL` and the tag in `.github/actions/model/action.yml`.
