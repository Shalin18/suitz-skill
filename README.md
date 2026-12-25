# The Firm

A skill for [Claude Code](https://claude.com/claude-code) that runs your task through a small team of subagents. The Lead brings in a specialist only when it helps, and is the only one who reports to you. Three levels let you choose between speed and thorough review.

It works for coding, research, writing, analysis and planning.

## Install

You need Claude Code 2.1.275 or later, and Python 3.8 or later as `python3`. In Claude Code, run:

```text
/plugin install the-firm --marketplace Shalin18/the-firm
```

Start a new session, then type `/firm` and your task. If another skill uses that name, type `/the-firm:firm`.

To update, run `claude plugin marketplace update the-firm`, then `claude plugin update the-firm@the-firm` in your terminal. Then run `/reload-plugins` in each Claude Code session that is already open, or start a new one: an open session keeps the version it started with. If `/firm` does not suggest `[base|mid|max]`, that session is still on an old version. To uninstall, run `claude plugin uninstall the-firm@the-firm`. Your saved settings stay in `~/.claude/the-firm/`, and agents you added stay in `~/.claude/agents/the-firm/`, until you delete those folders.

## Use

```text
/firm build a CSV import with tests
/firm base summarise the notes in docs/
/firm mid add a login page
/firm max review our payment code before release
/firm ask Harvey which pricing option to choose
```

| Level | What happens | Use it for |
|---|---|---|
| `/firm base` | The Builder (Benjamin) does the job on Sonnet, and the Lead runs its tests once and reports, without small talk. No separate review, not even for security | Everyday work |
| `/firm mid`, or just `/firm` | The Lead does most of the work and brings in the people and reviews that the risk calls for. The Security Reviewer (Samantha) checks all security work | Logins, payments, uploads, and anything others rely on |
| `/firm max` | The Lead works at high effort and picks from the whole team. Both reviewers check the result, and fixes go back to them for up to three rounds | Work where a mistake would be very expensive |

Each level sets the Lead's [effort](https://code.claude.com/docs/en/model-config#adjust-effort-level) for that turn, whatever your session uses.

The Firm stays on for later tasks in the session. You can also set limits in plain words, such as "use one subagent at most" or "skip the review".

### Turn it on and off

| To | Do this |
|---|---|
| Turn it on for this session | Type `/firm` and your task |
| Turn it off for this session | Send `firm off` as its own message. Its approval prompts and receipts stop too |
| Disable the whole plugin | Run `claude plugin disable the-firm@the-firm` in your terminal, then start a new session |
| Enable it again | Run `claude plugin enable the-firm@the-firm` in your terminal, then start a new session |

Every new session starts with The Firm off. Disabling the plugin keeps your saved settings and the agents you added.

## The team

Each role has a nickname, and you can use either one. Each guide lists example tasks, from software to business, science and everyday life.

| Role (nickname) | What they do | Guide |
|---|---|---|
| Lead (Jessica) | Runs the job, does most of the work and reports to you | [Guide](docs/agents/lead/README.md) |
| Builder (Benjamin) | Code, debugging, automation and data | [Guide](docs/agents/builder/README.md) |
| Researcher (Mike) | Wide research and unfamiliar codebases | [Guide](docs/agents/researcher/README.md) |
| Analyst (Rachel) | Long analysis, documents and drafting | [Guide](docs/agents/analyst/README.md) |
| Strategist (Harvey) | Strategy and hard choices | [Guide](docs/agents/strategist/README.md) |
| UX Adviser (Donna) | User needs, UX and messaging | [Guide](docs/agents/ux/README.md) |
| Planner (Katrina) | Plans, operations and well-defined execution | [Guide](docs/agents/planner/README.md) |
| Reviewer (Louis) | Reviews finished work | [Guide](docs/agents/reviewer/README.md) |
| Security Reviewer (Samantha) | Attacks work that must not fail | [Guide](docs/agents/security/README.md) |

## How it works

- **Few people by default.** Every extra person costs tokens and time, so work is split only when there is a clear gain.
- **Review follows risk**, except at `base`, which has no separate review. The Lead checks low-risk work, the Reviewer checks medium and high-risk work, and the Security Reviewer checks anything security-related.
- **Result first.** You see the result as soon as it is built and tested, marked as not final while the review runs. An update follows.
- **A model for each job.** Routine work goes to a cheaper model. Difficult or risky work stays on your session's model.
- **A plan for difficult work.** Before building, the Lead shows a plan of at most six lines: who does each part, on which model, and the check that proves it.
- **A stronger model when needed.** Anyone on Haiku or Sonnet has a token and time budget. If they go well over it, the plugin stops them, and the Lead restarts the same person on Opus from the saved files. A running agent cannot change model, so a switch costs some extra tokens. A model you chose yourself is never switched.

## Approvals

While The Firm is on, Claude Code stops and asks you before common risky actions, by the Lead or anyone on the team, **even in bypass-permissions mode**:

- pushing, publishing, deploying or changing a live service
- deleting files outside temporary folders, discarding uncommitted work or deleting database records
- sending email, messages or data to another service
- actions through connectors, such as sending mail, buying or placing an order

In a run where nobody can answer, such as `claude -p`, these actions are refused. Sessions where you have not used The Firm are not affected.

**This is a safety net, not a sandbox.** It recognises commands and connector names, so an unusual command or a script that does something risky inside can get past it. Keep backups, and use Claude Code's own permission rules for anything critical.

## Receipts

Each finished job ends with a receipt. The Lead says who did what, what was checked, what was not, and what you need to decide. The plugin adds the figures it measured from the session log: the people and models used, time, tokens and approval prompts. Tokens are approximate, because the log can miss the last few lines. For cost, use Claude Code's `/usage`.

## Settings

You can change each person's nickname and model. Ask in plain words:

```text
/firm call Harvey Max
/firm always use Sonnet for the Builder
/firm show the team settings
/firm reset the team settings
```

- **Models:** `haiku`, `sonnet` or `opus` always uses that model, and `session` uses the same one as your session. With `auto`, the default, the Lead picks one for each job. The Lead always uses your session's model.
- **They survive updates.** Settings are saved in `~/.claude/the-firm/settings.json`, outside the plugin.
- A cheaper model for the Reviewer or Security Reviewer may miss serious problems.

## Add your own people

You can add up to 12 specialists of your own. Describe what you need:

```text
/firm add a Tax Adviser called Nina who answers VAT questions
/firm ask Nina which VAT rate applies to this invoice
/firm remove Nina
```

- The Lead suggests the details if you leave any out, and adds the person when you agree. They can only read files unless you ask for `edit` access.
- The Lead decides when they are worth using, or you can ask for them by name. The same approval rules apply to them.
- They are saved in `~/.claude/the-firm/team.json` and `~/.claude/agents/the-firm/`, so they survive updates. A removed person's file is kept in `~/.claude/the-firm/removed/`.
- **Add one only for something the team lacks**, such as your company's rules or a special method. In our tests, seven general specialists (trading, hedge funds, medicine, contracts, compliance, negotiation and hiring) gave no clear gain over the Lead alone, and separate agents took about twice the time and cost.

## Benchmark

Measured on version 1.2 in December 2026, at list price. Each level and Claude Code alone built the same four projects: a permit registry, a paper-trading desk, payment reconciliation and a job queue. Together they have 82 hidden tests.

| All four projects | Claude Code, Opus | Claude Code, Sonnet | `/firm base` | `/firm mid` |
|---|---|---|---|---|
| Time | 1,075 s | 1,034 s | **538 s** | 2,074 s |
| Cost | $3.96 | $1.77 | **$1.50** | $6.58 |
| Hidden tests passed | all | 81 of 82 | 163 of 164 | all (164 of 164) |
| Attacks withstood | 12 of 20 | 6 of 10 | 20 of 20 | 20 of 20 |
| Builds per project | 2 or 3 | 1 | 2 | 2 |

`/firm max` has finished three of the four, one build each: 3,260 s and $12.52, against 1,302 s and $4.04 for `mid` on the same three. It passed all 57 hidden tests, so it scored no higher than `mid`.

- **`base` took 50% less time and cost 62% less than Claude Code on Opus.** Most of the cost saving comes from building on Sonnet. Against Claude Code on Sonnet, it cost 15% less and took 48% less time, but that rests on one Sonnet build per project, and one of those was unusually slow.
- **`base` missed one hidden test in eight builds**: it refused an edit that contained extra fields.
- **`mid` costs more than Claude Code alone.** You pay for an independent review and a result with no misses in eight builds.
- **The attack score favours The Firm.** Its instructions cover some of the five attacks.

See the [full results, limits and rejected designs](benchmarks/results/levels-1.2/README.md), and the [earlier benchmark of version 1.0](benchmarks/results/run-1/README.md), where scored quality was a tie and The Firm cost more than Claude Code alone.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Privacy

The plugin runs on your computer and sends nothing anywhere itself. It reads the session log to add up the receipt, and keeps a small file for each session with the job's start time and the number of approval prompts. Those files are removed after 30 days.

## Licence

Free to use, for personal or work purposes, under the [Firm Skill Licence](LICENSE). This is not an open-source licence:

- **You may** change the models and nicknames, and add your own agents.
- **You may not** change anything else, or republish or sell the skill, without written permission. Share a link to this repository instead.
- **Your work is yours.** The licence makes no claim over what you create with the skill.

## Note

This is an independent project. It is not affiliated with or endorsed by Anthropic.
