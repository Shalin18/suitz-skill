# Security policy

## Supported versions

Only the latest version gets security fixes. To update, run `claude plugin marketplace update the-firm`, then `claude plugin update the-firm@the-firm`.

## Report a problem

**Please do not open a public issue.** Use GitHub's private form instead: [report a vulnerability](https://github.com/Shalin18/the-firm/security/advisories/new). You need a GitHub account, and only the maintainer can see the report.

Please include:

- the plugin version (`claude plugin list`), your Claude Code version and your operating system
- the steps or the exact command that show the problem
- what happened, and what you expected

Remove passwords, keys and private data first. This is a small project, so there is no guaranteed reply time and no paid reward.

## What counts

- A common risky command, such as a push, a deployment or a deletion, that runs without the approval prompt while The Firm is on
- A way for a file, web page or agent to switch the approval prompts off
- A way to make the plugin run commands, or read or change files, that it should not

The approval prompts are a safety net, not a sandbox, and the [README](README.md#approvals) explains their limits. Reports of new ways past them are still welcome.

For problems in Claude Code itself, report them to Anthropic.
