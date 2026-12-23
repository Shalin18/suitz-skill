# Results, run 1 (incomplete)

11 of 15 runs are finished. The rest stopped at a usage limit and will be run later. Each cell is hidden tests passed, time to the final result and cost at list price. One run each, on a busy computer, so times are rough.

| Project | The Firm | Claude Code alone | cavecrew |
|---|---|---|---|
| permits | 22/22, 784 s, $1.64 | 22/22, 252 s, $1.03 | 22/22, 396 s, $1.05 |
| papertrade | 25/25, 988 s, $2.25 | 25/25, 427 s, $1.69 | 25/25, 605 s, $1.66 |
| coldchain | 15/16, 686 s, $1.24 | 15/16, 237 s, $0.82 | 15/16, 843 s, $1.15 |
| microgrid | 16/16, 314 s, $0.93 | 16/16, 414 s, $1.10 | not finished |
| reconcile | not finished | not finished | not finished |

**So far this shows no quality difference.** Every finished contender scored the same on every project.

All three failed the same check, `coldchain` `test_no_shops`. The brief does not say whether an empty list of shops is valid, so this check is under review.

cavecrew was loaded with only its own skill and agents, without the rest of the caveman plugin.
