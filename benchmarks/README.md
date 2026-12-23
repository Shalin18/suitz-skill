# Benchmark: real-world projects

Does The Firm produce better work than Claude Code alone, or than another subagent plugin? These five projects are small versions of systems people rely on around the world.

| Project | What it is | What can go wrong | Hidden tests |
|---|---|---|---|
| [permits](tasks/permits/brief/spec.md) | Building-permit approvals registry for a city | Lost deadlines, two permits from one decision, quietly changed records | 22 |
| [papertrade](tasks/papertrade/brief/spec.md) | Paper-trading desk with live updates and pretend money | Overspending, wrong profit, missed updates | 25 |
| [coldchain](tasks/coldchain/brief/spec.md) | Physics simulation that plans deliveries to waste less food | Wrong heat or spoilage maths, a plan that is not the best | 15 |
| [microgrid](tasks/microgrid/brief/spec.md) | Solar, battery and diesel schedule for a village | Impossible schedules, wasted fuel | 16 |
| [reconcile](tasks/reconcile/brief/spec.md) | Matching bank payments to an exporter's invoices | Misread amounts, money applied to the wrong invoice | 17 |

## Results

In [run 1](results/run-1/README.md), all three contenders passed every hidden test. The Firm cost more than Claude Code alone on four of the five projects.

## Rules, fixed before the first run

1. Every contender gets the same brief, model, effort and instructions in an empty folder, without web access or the hidden tests.
2. **Quality comes first.** The score is the number of hidden tests passed. Each test checks something the brief states. Time and cost are reported but do not change the score.
3. The first finished attempt counts. Nobody gets a second try or a hint.
4. Every finished run is published, including ties and losses. A run cut off by a usage limit or a crash of the test machine is repeated and does not count.
5. If a hidden test turns out to contradict its brief, it is corrected for everyone, all runs are graded again, and the change is listed with the results.

## Run it yourself

You need Claude Code, Python 3.12 and, for grading `microgrid`, `scipy`. This spends real usage.

```bash
python3 benchmarks/run.py --out /tmp/firm-bench permits:plain permits:firm
```

To check your own solution against one project:

```bash
TARGET=/path/to/your/solution python3 benchmarks/tasks/permits/hidden/test_hidden.py
```
