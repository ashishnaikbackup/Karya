# Karya

An agent that lives in this repository and grows a free study-tools website. No installs, no server.

## Set up (once)
1. Settings > Pages > Source: **GitHub Actions**.
2. Actions tab > Deploy site > Run workflow.
3. Open https://ashishnaikbackup.github.io/Karya/

No keys. It runs an open model inside GitHub Actions, so replies take a few minutes and are much weaker than large paid models.

## Runs by itself
| When | What |
|---|---|
| daily | reflects, notes ideas |
| Mon, Thu | writes a guide |
| Saturday | builds a small app |
| nightly | takes its self-test and tries a better strategy |
| Sunday | tests other listed models and switches only to a higher scorer |

**Autopilot is on:** guides and apps that pass the checks publish without review. Turn off with `/autopilot off`. Code changes (`/upgrade`) always wait for your Merge. The contest also checks a short list of expected newer models (`WATCH` in `agent/models.py`). Add others with `/model name:tag`.

## Earning
GitHub Pages is not for running an online business. Add a voluntary support link with `/support https://...`. Ads or sales need another host and your own accounts. Income depends on visitors and may be zero.

## On the site
| Page | What you can do | Needs |
|---|---|---|
| Studio | chat, build apps, save and teach, all on your device (heavy on phones; use Agent there) | a browser with WebGPU |
| Agent | talk to the GitHub agent and run its controls | optional token (Issues only, this repo) to stay on the page |
| Dashboard, Apps, Guides, tools | read and use | nothing |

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

## Safety
- Only the repository owner can trigger it.
- Code changes are never merged automatically. It cannot edit workflows or `agent/safety.py` through `/upgrade`.
- This repo is **public**: issues and `memory/` are visible to everyone. Never write private information or keys here.

## Limits
No browsing, no control of phone apps, TV or games. One small model on a 4-core runner. Change it with `KARYA_MODEL` and the tag in `.github/actions/model/action.yml`.
