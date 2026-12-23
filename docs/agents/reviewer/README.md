# Reviewer (Louis)

**Checks the work: exacting review before you rely on it.**

Starts with the claims that would do the most damage if wrong, tests them, and reports only real problems.

| | |
|---|---|
| Role | Reviewer |
| Nickname | Louis |
| Agent name | `the-firm:firm-reviewer` |
| Tools | Read files and run commands. It has no file-editing tools |

## What to ask for

| Area | Example tasks |
|---|---|
| Software | Check code against its requirements, look for missed edge cases, confirm the tests prove something |
| Finance | Recalculate totals, check formulas and find figures that disagree |
| Law | Check a draft against its brief for missing terms, wrong dates and inconsistent definitions |
| Research | Check that the sources support the claims and the statistics are right |
| Health information | Check a document against the guidance it cites. A clinician still has to approve it |
| Business | Test a proposal for gaps, wrong assumptions and broken promises |
| Data | Look for duplicates, impossible values and rows that went missing |
| Personal | Check an application, tax worksheet or itinerary before you send it |

These are examples, not limits.

## How to ask

Use the role or the nickname:

```text
/firm ask the Reviewer to check this spreadsheet against the bank statements
/firm ask Louis whether this code does everything in spec.md
```

## What you get back

Pass or needs changes, then each problem with its location, evidence, fix and a way to reproduce it, and what was not checked.

## Not the right choice for

Fixing what it finds. It reports, and someone else makes the change.

[Back to the team](../../../README.md#the-team)
