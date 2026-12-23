# Results, run 1

Five projects, three contenders, one run each, December 2026, Claude Opus 5.6 at medium effort. Each cell is hidden tests passed, time to the final result and cost at list price.

| Project | The Firm | Claude Code alone | cavecrew |
|---|---|---|---|
| [permits](../../tasks/permits/brief/spec.md) | 22/22, 784 s, $1.64 | 22/22, 252 s, $1.03 | 22/22, 396 s, $1.05 |
| [papertrade](../../tasks/papertrade/brief/spec.md) | 25/25, 988 s, $2.25 | 25/25, 427 s, $1.69 | 25/25, 605 s, $1.66 |
| [coldchain](../../tasks/coldchain/brief/spec.md) | 15/15, 686 s, $1.24 | 15/15, 237 s, $0.82 | 15/15, 843 s, $1.15 |
| [microgrid](../../tasks/microgrid/brief/spec.md) | 16/16, 314 s, $0.93 | 16/16, 414 s, $1.10 | 16/16, 2094 s, $1.47 |
| [reconcile](../../tasks/reconcile/brief/spec.md) | 17/17, 267 s, $1.06 | 17/17, 253 s, $0.74 | 17/17, 305 s, $0.77 |
| **Total** | **95/95**, 3039 s, $7.12 | **95/95**, 1583 s, $5.38 | **95/95**, 4243 s, $6.10 |

**The scored quality is a tie.** The Firm cost more than Claude Code alone on four of the five projects.

## One check was removed

All three contenders first scored 15/16 on `coldchain`. The failed check, `test_no_shops`, expected an empty list of shops to give an empty plan. The brief does not say that, so the check broke rule 2. It was removed and all three were graded again. The order of the contenders did not change.

## Outside the score: a connection flood

The Firm's Security Reviewer found that both of its servers could be blocked by many unfinished connections, and the Lead fixed this. The same flood was then tried on all six server builds:

| 2,500 unfinished connections (attempted) | The Firm | Claude Code alone | cavecrew |
|---|---|---|---|
| permits | Slow: 2 of 4 requests answered, then recovered | Stopped answering | Stopped answering |
| papertrade | 4 of 4 requests answered | Stopped answering | Stopped answering |

This check was chosen **after** reading the Security Reviewer's findings, so it favours The Firm and does not count towards the score. The briefs did not ask for flood protection.

## Limits

- One run each, so small differences may be chance.
- The tests were too easy to separate the contenders: all reached full marks.
- Runs shared one busy laptop, so times are rough.
- The author of The Firm's benchmark also wrote the briefs and tests.
- cavecrew was loaded with only its own skill and agents, without the rest of the caveman plugin.
