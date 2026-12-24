# The Firm

A skill for [Claude Code](https://claude.com/claude-code) that runs your task through a small team of subagents. The Lead does the work alone by default, brings in a specialist only when it helps, and is the only one who reports to you.

It works for coding, research, writing, analysis and planning.

## Install

You need Claude Code 2.1.275 or later, and Python 3.8 or later as `python3`. In Claude Code, run:

```text
/plugin install the-firm --marketplace Shalin18/the-firm
```

Start a new session, then type `/firm` and your task. If another skill uses that name, type `/the-firm:firm`.

To update, run `claude plugin marketplace update the-firm`, then `claude plugin update the-firm@the-firm` in your terminal. To uninstall, run `claude plugin uninstall the-firm@the-firm`. Your saved settings stay in `~/.claude/the-firm/`, and agents you added stay in `~/.claude/agents/the-firm/`, until you delete those folders.

## Use

```text
/firm build a CSV import with tests
/firm quick summarise the notes in docs/
/firm full review our payment code before release
/firm ask Harvey which pricing option to choose
```

| Mode | What happens |
|---|---|
| `/firm quick` | The Lead, plus one person at most. No separate review, except for security work |
| `/firm` | The Lead decides who is needed, and the level of risk decides the review |
| `/firm full` | Everyone relevant to the task, with both reviewers |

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

- **Solo by default.** Every extra person costs tokens and time, so work is split only when there is a clear gain.
- **Review follows risk.** The Lead checks low-risk work, the Reviewer checks medium and high-risk work, and the Security Reviewer checks anything security-related.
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

Five [real-world projects](benchmarks/README.md), scored with 95 hidden tests: a permit registry, a paper-trading desk, a food-delivery simulation, a village power schedule and payment reconciliation.

| Project | The Firm | Claude Code alone | cavecrew |
|---|---|---|---|
| [permits](benchmarks/tasks/permits/brief/spec.md) | 22/22, 784 s, $1.64 | 22/22, 252 s, $1.03 | 22/22, 396 s, $1.05 |
| [papertrade](benchmarks/tasks/papertrade/brief/spec.md) | 25/25, 988 s, $2.25 | 25/25, 427 s, $1.69 | 25/25, 605 s, $1.66 |
| [coldchain](benchmarks/tasks/coldchain/brief/spec.md) | 15/15, 686 s, $1.24 | 15/15, 237 s, $0.82 | 15/15, 843 s, $1.15 |
| [microgrid](benchmarks/tasks/microgrid/brief/spec.md) | 16/16, 314 s, $0.93 | 16/16, 414 s, $1.10 | 16/16, 2094 s, $1.47 |
| [reconcile](benchmarks/tasks/reconcile/brief/spec.md) | 17/17, 267 s, $1.06 | 17/17, 253 s, $0.74 | 17/17, 305 s, $0.77 |
| **Total** | **95/95**, 3039 s, $7.12 | **95/95**, 1583 s, $5.38 | **95/95**, 4243 s, $6.10 |

**Scored quality was a tie**, and The Firm cost more than Claude Code alone on four of the five. Outside the score, only The Firm's two servers recovered from a flood of unfinished connections, a weakness its Security Reviewer found. That check was chosen afterwards, so treat it as an example, not proof. See the [full results and limits](benchmarks/results/run-1/README.md).

These results are for version 1.0. In [tuning runs](benchmarks/results/tuning-1.1/README.md), version 1.1 also passed every hidden test and both servers withstood the flood, but it cost more than 1.0 on those two projects.

### How the modes compare

One coding task, a job queue for agents, scored with 18 hidden tests. Every contender passed all 18.

| | First result | Final result | Cost | Review |
|---|---|---|---|---|
| `/firm quick` | 116 s | 117 s | $0.48 | None |
| `/firm` | 123 s | 206 s | $0.81 | Reviewer |
| `/firm full` | 132 s | 497 s | $1.31 | Reviewer and Security Reviewer |
| Claude Code without the skill | 135 s | 135 s | $0.55 | None |

The `/firm` rows are single runs, and the last row is the average of two. Costs are at list price in December 2026, on Claude Opus 5.6. In the `full` run, the reviewers led to three fixes for problems the hidden tests did not cover.

For simple, low-risk work, Claude Code on its own performs about the same. The skill is most useful when a mistake would be expensive.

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
