# Herdr PZN Template

[Bahasa Indonesia](README.md)

![Template mockup: Explorer, chat with Rani, and the Board, with sample data](docs/mockup.png)

One coordinator agent named **Rani** and many workers, on one [Herdr](https://github.com/herdrdev/herdr) screen. Inspired by a Programmer Zaman Now video, [Programmer Wajib Punya AI Agent Harness](https://www.youtube.com/watch?v=4SwP4-2CL54) (in Indonesian). This is a community project, not an official PZN or Herdr one.

You talk to Rani. Rani picks the repo, starts workers, watches them, and asks when it needs your decision.

The screens and Rani's instructions are in Indonesian. To have Rani answer in English, change the style line in `~/rani/CLAUDE.md`. The Indonesian README has more detail than this page.

## Install with an agent

Paste this into Claude Code or another agent that can use a terminal:

```text
Install the Herdr template from https://github.com/egagofur/herdr-pzn-template.
Clone it to ~/herdr-pzn-template, read AGENTS.md inside, and follow its steps.
Ask me about the options listed there first, and show me the --dry-run result before installing.
Don't ask for tokens or passwords; if a login is needed, I'll do it.
```

## Install by hand

You need [Herdr](https://github.com/herdrdev/herdr), [Claude Code](https://claude.com/claude-code), Git, and Python 3.9+. `gh` and `glab` are optional.

```bash
git clone https://github.com/egagofur/herdr-pzn-template ~/herdr-pzn-template
cd ~/herdr-pzn-template
python3 install.py --check
python3 install.py --repo-root ~/code --github
herdr-app do layout.switch '{"name":"rani"}'
python3 -I ~/rani/scripts/start.py
```

Open the **rani** tab, answer the trust dialog, then type something like `start a worker for the online-store project`.

Useful commands:

| Command | What it does |
|---|---|
| `python3 install.py --doctor` | Checks the install and says how to fix each problem. Changes nothing |
| `python3 -I ~/rani/scripts/demo.py on` | Fills the Inbox and Kanban with samples. `off` removes them |
| `git pull --ff-only && python3 install.py` | Updates |
| `python3 install.py --uninstall` | Removes the template. Your config and data in `~/rani` stay |

## What you get

| Screen | Purpose |
|---|---|
| Explorer | Every space and tab, with each agent's status |
| Board / Worker | Daily summary, what needs an answer, one worker's details |
| Inbox | Questions and notes. Pick an answer and it goes to Rani |
| PR, Issue | From GitHub and GitLab, read-only, with CI, conflict, and review status |
| Kanban | Queued, in progress, needs an answer, done, plus session history |
| Ringkasan (summary) | Cost, items, permissions, and inbox per day |

Each worker is its own agent session in its own git worktree, on branch `feature/<item>`. Finished worktrees can be removed one at a time with `cleanup.py`, which refuses when there is work you could lose.

Workers run Claude Code by default. Factory's Droid and the Antigravity CLI also work, per task or as the default in `~/rani/config.json`. Using another agent sends that project's code to its provider.

**Rename Rani.** Click GANTI NAMA on the Board, or run `python3 -I ~/rani/scripts/name.py set "Siti"`. The tab, the running session and all texts follow; close running workers first. The `rani` folder and `rani.*` commands stay.

**Laptop modes.** Agents are light; the MCP servers each session starts are not. On one 8 GB Mac with about 10 MCP servers, a Claude Code session took about 880 MB, and about 90 MB without them. The mode is picked from your RAM, and you can change it on the Board or with `laptop.py set <mode>`:

| Mode | RAM | Workers | MCP servers | Checks for updates |
|---|---|---|---|---|
| `programmer-gaji-umr` ("minimum-wage programmer") | under 16 GB | 3 | off | every 15 minutes |
| `orang-have` ("the well-off") | 16 GB and up | 5, or 10 from 30 GB | on | every 5 minutes |

**Optional, all off by default:** message adapters for Mattermost and Slack that put unanswered mentions and DMs in the Inbox (Slack hasn't been tested with a real workspace), and background notifications on macOS.

## Safety

- No tokens in the repo, config, or data. Logins stay with `gh`, `glab`, and each adapter's CLI.
- The installer needs no sudo, downloads nothing, and backs up files it overwrites.
- The board only reads from GitHub, GitLab, Mattermost, and Slack.
- Before Rani or a Claude worker pushes, opens or merges a PR, comments, publishes, deploys, or sends a message, a hook asks you to confirm. A worker may push normally to its own branch. For Droid workers the action is denied, and Rani runs it after you approve. Antigravity uses its own permission prompts.
- This is a guard against an agent's mistakes, not a sandbox. A script that calls an API by itself, clicks in a browser, and Claude sessions you open outside the template are not caught. Keep branch protection on for important branches.
- Whatever you forward to Rani is also sent to your AI model provider. Check your company's rules.

## License

[MIT](LICENSE). Fonts, icons, and parts of Herdr have their own licenses: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
