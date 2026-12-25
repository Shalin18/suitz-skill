# The three levels in version 1.2

Run on 24 and 25 December 2026 with Claude Code on one 8 GB Mac, up to three builds at a time. The session model was Claude Opus 5.6 at medium effort, except for the Claude Code runs on Sonnet 5.6. Costs are at list price. Figures are averages per project.

| Project | Claude Code, Opus | Claude Code, Sonnet | `base` | `mid` | `max` |
|---|---|---|---|---|---|
| permits | 271 s, $1.04 | 156 s, $0.40 | 146 s, $0.40 | 636 s, $1.78 | 1,659 s, $6.29 |
| papertrade | 474 s, $1.67 | 352 s, $0.71 | 181 s, $0.45 | 772 s, $2.54 | not finished |
| reconcile | 174 s, $0.65 | 149 s, $0.34 | 117 s, $0.35 | 336 s, $1.16 | 718 s, $3.46 |
| queue | 156 s, $0.60 | 377 s, $0.32 | 95 s, $0.29 | 330 s, $1.10 | 883 s, $2.77 |
| **Total** | 1,075 s, $3.96 | 1,034 s, $1.77 | **538 s, $1.50** | 2,074 s, $6.58 | |
| Hidden tests | all passed | 81 of 82 | 163 of 164 | 164 of 164 | 57 of 57 |
| Attacks withstood | 12 of 20 | 6 of 10 | 20 of 20 | 20 of 20 | 5 of 5 |

The [attacks](../../attacks.py) run only on `permits` and `papertrade`, five on each build. A few times and costs differ slightly from the raw files because of rounding.

## The two misses

- **`base`, permits, build 2:** answered 400 to an edit with extra fields instead of ignoring them. The brief does not say which is right.
- **Claude Code on Sonnet, papertrade:** accepted an order with an empty `client_id`. The brief does not clearly rule it out.

## Limits

- One or two builds per project for most setups. Times for the same setup vary, in the worst cases by about half.
- The levels were tuned on these projects, so this is not independent evidence.
- The Firm's instructions cover some of the attacks. The attacks were written after reading earlier security reviews.
- The attack with 400 clients that never read was cut to 200 for everyone, because at 400 the test computer ran out of network buffers and working servers looked broken.
- Two of the Claude Code builds on Opus come from run 1.
- `max` was stopped by a usage limit on `papertrade`, and has one build of each other project.
- After these runs, one line was added so that `base` respects a model the user has set for the Builder.

## Designs that were tried and dropped

Every finished run is in [`tuning/`](tuning).

| Folder | Design | Why it was dropped |
|---|---|---|
| `quick-1.1` | Quick mode in version 1.1 | No clear gain over Claude Code |
| `quick-with-security` | Quick mode with a security review | 16 of 20 attacks withstood, at 71% more cost than without |
| `quick-without-security` | Quick mode without it | Slower and dearer than Claude Code on Opus |
| `quick-self-check` | The Lead runs a fixed list of attacks | Withstood all 10 attacks, but slower than the security review for about the same cost |
| `base-low-effort-opus` | The Lead alone on Opus at low effort | 22% slower and 6% dearer than Claude Code on Opus |
| `base-sonnet-lead` | The whole session on Sonnet | Slower and dearer than handing the job to a Builder on Sonnet |
| `base-before-no-filler` | `base` before small talk was removed | Replaced by the final version |
| `firm-1.1`, `low-effort-lead`, `low-effort-compact`, `sonnet-lead` | Version 1.1 and three cheaper versions of it | `mid` is based on `low-effort-lead` |

`quick-1.1-claude-opus` and `claude-opus-low-effort` are Claude Code runs for comparison.
