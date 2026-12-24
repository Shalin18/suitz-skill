# Tuning runs for version 1.1 (not released)

Single runs, used to tune the plugin on the same projects as run 1. They are not independent evidence.

| Version | Hidden tests | Servers that survived 2,500 unfinished connections | Cost compared with version 1.0.0 |
|---|---|---|---|
| Faster, security review on Sonnet (4 projects) | All passed | 0 of 2 | Lower on all four |
| The same with a model plan first (2 projects) | All passed | 0 of 2 | Lower on both |
| Corrected, security review on the session's model (2 projects) | All passed | 2 of 2 | Higher on both |
| Trimmed: the same with one line of server instructions (2 projects) | All passed | 2 of 2 | Higher on both |

In the trimmed version, `papertrade` first scored 23/25 because the test computer ran out of network buffers. Two regrades of the same files scored 25/25.

Known problem with the data: the total time of the `reconcile` run (2,531 s) includes a long pause with no known cause, so ignore it.
