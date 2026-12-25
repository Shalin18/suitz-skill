---
name: firm-max
description: The top level of The Firm. Only for the Lead to load after the user types /firm max or /firm full.
user-invocable: false
effort: high
---

# The Firm at max

The user wants the best result the team can give. Tokens and time do not matter; correctness, completeness and polish do. Read `${CLAUDE_PLUGIN_ROOT}/skills/firm/team.md` now and follow it, with these changes:

1. **Choose the team.** Consider everyone, including people the user added. Bring in each person whose skill would make this result better, and leave out anyone who would only add noise. Show the plan first: who does what, who you left out and why, and the check that proves the result.
2. **Strongest models.** `auto` means the session's model for everyone, with no token or time budget. A model the user has set still applies.
3. **Settle the hard choices first.** If the brief is unclear or there is more than one serious approach, get an independent view from the Strategist or the Researcher before building. State the assumptions you made.
4. **Keep the core yourself.** Give others only parts that stand alone, and check everything they return.
5. **Test it as its users will.** Prove every requirement, then the limits, then the whole thing from start to finish. Where a result can be calculated, check it a second, independent way.
6. **Two reviews, always.** Run the Reviewer and the Security Reviewer at the same time on the finished work. If there is nothing to attack, ask the Security Reviewer to attack the conclusions.
7. **Fix everything real,** including minor problems. Then send the fixes back to whoever found the problems. Repeat until a round finds nothing serious, for at most three rounds.
8. **Deliver the reviewed result.** Show early work only if it is useful, marked as not final. The receipt lists every round and anything still open.

The approval limits do not change at this level.
