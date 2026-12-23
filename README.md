# Suitz

A skill for [Claude Code](https://claude.com/claude-code) that runs your task through a small team of subagents. The Lead does the work alone by default, brings in a specialist only when it helps, and is the only one who reports to you.

It works for coding, research, writing, analysis and planning.

## Install

You need Claude Code and Git. While this repository is private, you also need to be invited to it and signed in to GitHub.

**For all your projects** (macOS, Linux or WSL):

```bash
git clone https://github.com/Shalin18/suitz-skill.git
cd suitz-skill
mkdir -p ~/.claude/skills/suitz ~/.claude/agents
cp skills/suitz/SKILL.md ~/.claude/skills/suitz/
cp agents/suitz-*.md ~/.claude/agents/
```

**For one project only:** copy the same files into `.claude/skills/suitz/` and `.claude/agents/` inside that project.

Both options replace any existing files with the same names. Start a new Claude Code session afterwards, then type `/suitz`.

**Update:** run `git pull` in the `suitz-skill` folder, then repeat the `mkdir` and `cp` commands.

**Uninstall:**

```bash
rm ~/.claude/skills/suitz/SKILL.md
rmdir ~/.claude/skills/suitz
rm ~/.claude/agents/suitz-{builder,researcher,analyst,strategist,ux,planner,reviewer,security}.md
```

## Use

```text
/suitz build a CSV import with tests
/suitz quick summarise the notes in docs/
/suitz full review our payment code before release
```

| Mode | What happens |
|---|---|
| `/suitz quick` | The Lead, plus one person at most. No separate review, except for security work |
| `/suitz` | The Lead decides who is needed, and the level of risk decides the review |
| `/suitz full` | Everyone relevant to the task, with both reviewers |

The skill stays on for later tasks in the session. Say `suitz off` to stop it. You can also set limits in plain words, such as "use one subagent at most", "skip the review" or "ask me before editing anything".

## The team

Each role has a nickname. You can use either one.

| Role (nickname) | Agent | What they do |
|---|---|---|
| Lead (Jessica) | Your main session | Leads, does most of the work and reports to you |
| Builder (Benjamin) | `suitz-builder` | Code, debugging, automation and data |
| Researcher (Mike) | `suitz-researcher` | Wide research and unfamiliar codebases |
| Analyst (Rachel) | `suitz-analyst` | Long analysis, documents and drafting |
| Strategist (Harvey) | `suitz-strategist` | Strategy and hard choices |
| UX Adviser (Donna) | `suitz-ux` | User needs, UX and messaging |
| Planner (Katrina) | `suitz-planner` | Plans, operations and well-defined execution |
| Reviewer (Louis) | `suitz-reviewer` | Reviews finished work |
| Security Reviewer (Samantha) | `suitz-security` | Attacks work that must not fail, and reviews all security work |

These two requests go to the same agent:

```text
/suitz ask the Strategist which pricing option to choose
/suitz ask Harvey which pricing option to choose
```

Nicknames work in plain requests like these. Where Claude Code needs an exact agent name, use the one in the Agent column.

## How it works

- **Solo by default.** Every extra person costs tokens and time, so work is split only when there is a clear gain.
- **Review follows risk.** The Lead checks low-risk work, the Reviewer checks medium and high-risk work, and the Security Reviewer checks anything security-related.
- **Result first.** You see the result as soon as it is built and tested, marked as not final while the review runs. An update follows.
- **A model for each job.** Routine work goes to a cheaper model. Difficult or risky work stays on your session's model.
- **You approve what matters.** The team is told to ask before pushing, deploying, publishing, sending messages, spending money or deleting data it did not create, unless you already asked for that exact action. It never places trades.

These approval limits are instructions, not a technical block. Use Claude Code's permission settings to enforce them.

## Benchmark

One coding task, a job queue for agents, scored with 18 hidden tests. Every contender passed all 18.

| | First result | Final result | Cost | Review |
|---|---|---|---|---|
| `/suitz quick` | 116 s | 117 s | $0.48 | None |
| `/suitz` | 123 s | 206 s | $0.81 | Reviewer |
| `/suitz full` | 132 s | 497 s | $1.31 | Reviewer and Security Reviewer |
| Claude Code without the skill | 135 s | 135 s | $0.55 | None |

The `/suitz` rows are single runs, and the last row is the average of two. Costs are at list price in December 2026, on Claude Opus 5.6. In the `full` run, the reviewers led to three fixes for problems the hidden tests did not cover.

For simple, low-risk work, Claude Code on its own performs about the same. The skill is most useful when a mistake would be expensive.

## Customise

You can change two things: the model each agent uses, and the nicknames. Both are in the team table in `~/.claude/skills/suitz/SKILL.md`:

```text
| Role (nickname)     | Agent type         | Model | Give them                   |
| Strategist (Harvey) | `suitz-strategist` | auto  | Strategy and hard choices … |
```

- **Model:** replace `auto` with `haiku`, `sonnet` or `opus` to always use that model, or with `session` to use the same model as your session. With `auto`, the Lead picks one for each job. The Lead always runs on your session's model.
- **Nickname:** change the name in brackets. To use the new nickname without typing `/suitz` first, change it in that agent's file in `~/.claude/agents/` too.

A cheaper model for the Reviewer or Security Reviewer may miss serious problems.

Start a new session after a change. Updating the skill replaces your settings, so note them down first.

## Licence

Free to use, for personal or work purposes, under the [Suitz Skill Licence](LICENSE). This is not an open-source licence:

- **You may** change the models and nicknames in your own copy.
- **You may not** change anything else, or republish or sell the skill, without written permission. Share a link to this repository instead.
- **Your work is yours.** The licence makes no claim over what you create with the skill.

## Note

This is an independent project. It is not affiliated with or endorsed by Anthropic.
