# Security Reviewer (Samantha)

**Tries to break it: security, stress and worst cases.**

Goes for the assumption that would do the most damage if wrong, and proves a weakness with a concrete failure instead of a theory.

| | |
|---|---|
| Role | Security Reviewer |
| Nickname | Samantha |
| Agent name | `the-firm:firm-security` |
| Tools | Read files, run commands, search the web. It has no file-editing tools |

## What to ask for

| Area | Example tasks |
|---|---|
| Software security | Test logins, permissions, uploads, secrets and handling of hostile input in your own systems |
| Reliability | Try huge, slow, broken and simultaneous requests |
| Money and records | Look for double payments, lost updates and ways around a limit |
| Privacy | Find personal data that is exposed, logged or kept for no reason |
| Plans | Find the single failure that would sink a launch or migration |
| Business | Attack a pricing model, contract position or forecast |
| Policies | Find loopholes and ways a rule could be abused |
| Personal | Check account safety, or test a big decision against bad outcomes |

These are examples, not limits.

## How to ask

Use the role or the nickname:

```text
/firm ask the Security Reviewer to test the upload form in this project
/firm ask Samantha what could make this launch plan fail
```

## What you get back

The most serious weakness first, with the scenario, evidence, fix and a way to reproduce it, then what held up.

## Not the right choice for

Testing systems you do not own or have no permission to test. It is also no substitute for a professional audit.

[Back to the team](../../../README.md#the-team)
