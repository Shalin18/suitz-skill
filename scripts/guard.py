"""Decides which actions need the user's approval.

This is a safety net for common risky actions, not a sandbox. A determined or
unusual command can get past it. When unsure, it asks.
"""
import os
import re
import tempfile
from urllib.parse import urlparse

SHELLS = {"su", "sh", "bash", "zsh", "dash", "ksh", "fish"}
CODE = {"python", "python3", "node", "ruby", "perl", "php", "deno", "bun", "osascript"}
WRAPPERS = {"sudo", "doas", "env", "nohup", "time", "command", "exec", "nice", "timeout", "gtimeout", "caffeinate",
            "builtin", "xargs", "stdbuf", "watch", "npx", "bunx", "pnpx", "uvx", "then", "do", "else", "if", "elif", "while", "until",
            "!", "{", "setsid", "ionice"}
VALUE_FLAGS = {"xargs": {"-I", "-n", "-P", "-L", "-s", "-d", "-E"}, "sudo": {"-u", "-g", "-h", "-p"}, "env": {"-u", "-C"},
               "nice": {"-n"}, "watch": {"-n"}, "caffeinate": {"-t", "-w"}, "timeout": {"-s", "-k"}, "gtimeout": {"-s", "-k"}}
JUNK = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".DS_Store"}
GH_READ = {"list", "view", "status", "diff", "checks", "clone", "search", "browse", "download", "watch", "checkout",
           "token", "get", "ls", "verify", "develop"}
CLOUD_WRITE = re.compile(r"^(create|delete|deploy|put|update|rm|rb|mb|cp|sync|mv|terminate|start|stop|reboot|run|set|send|publish|"
                         r"remove|modify|add|attach|detach|invoke|import|restore|reset|patch|apply|destroy|enable|disable|purge)\b")
CODE_RISK = re.compile(r"rmtree|os\.(remove|unlink|rmdir|system|popen)|\.unlink\(|unlinkSync|rmSync|rmdirSync|fs\.(rm|unlink|rmdir)|"
                       r"smtplib|sendmail|\b(requests|httpx|axios|session|client|http|got|ky|superagent)\.(post|put|patch|delete|request)\(|method\s*[=:]\s*['\"](POST|PUT|PATCH|DELETE)|"
                       r"git['\"\s,]+push|DROP\s+(TABLE|DATABASE)|DELETE\s+FROM|\bTRUNCATE\s|send\s+message|FileUtils\.rm", re.I)
SQL_RISK = re.compile(r"\b(DROP|TRUNCATE|DELETE\s+FROM|ALTER\s+TABLE\s+\S+\s+DROP)\b|dropDatabase|deleteMany|deleteOne", re.I)
PROTECTED = re.compile(r"plugins/data/the-firm|plugins/cache/the-firm|\.claude/settings[\w.]*\.json|\.claude/the-firm/")


def split_commands(text, depth=0):
    """Split shell text into simple commands (lists of words), including nested ones."""
    if depth > 25:
        raise ValueError("nested too deeply to check")
    commands, words, word, started, i, nested = [], [], "", False, 0, []
    text = text.replace("\\\n", " ")
    docs = []  # heredocs waiting for their body

    def end_word():
        nonlocal word, started
        if started:
            words.append(word)
        word, started = "", False

    def end_command():
        nonlocal words
        end_word()
        if words:
            commands.append(words)
        words = []

    def matching(start):
        depth, j, quote = 1, start, None
        while j < len(text):
            c = text[j]
            if c == "\\":
                j += 1
            elif quote:
                quote = None if c == quote else quote
            elif c in "'\"":
                quote = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if not depth:
                    return j
            j += 1
        return len(text)

    quote = None
    while i < len(text):
        c = text[i]
        if quote == "'":
            if c == "'":
                quote = None
            else:
                word += c
        elif c == "\\" and i + 1 < len(text):
            i += 1
            word, started = word + text[i], True
        elif text.startswith("$(", i) and not text.startswith("$((", i) or (not quote and text[i:i + 2] in ("<(", ">(")):
            j = matching(i + 2)
            nested.append(text[i + 2:j])
            made_temp = re.match(r"\s*mktemp(\s+(-d|-q|-t\s+[\w.-]+))*\s*$", text[i + 2:j])
            word, started, i = word + ("$(mktemp)" if made_temp else "$(…)"), True, j
        elif c == "`":
            j = text.find("`", i + 1)
            j = len(text) if j < 0 else j
            nested.append(text[i + 1:j])
            word, started, i = word + "$(…)", True, j
        elif quote == '"':
            if c == '"':
                quote = None
            else:
                word += c
        elif c in "'\"":
            quote, started = c, True
        elif c == "#" and not started:
            j = text.find("\n", i)
            i = (len(text) if j < 0 else j) - 1
        elif text.startswith("<<<", i):
            end_word()
            i += 2
        elif text.startswith("<<", i):
            m = re.match(r"<<-?\s*(['\"]?)([\w.-]+)\1", text[i:])
            end_word()
            if m:
                docs.append((m.group(2), words, bool(m.group(1))))
                i += m.end() - 1
            else:
                i += 1
        elif c == "\n":
            end_command()
            for tag, owner, quoted in docs:
                m = re.compile(r"^[\t ]*" + re.escape(tag) + r"[ \t]*$", re.M).search(text, i + 1)
                body = text[i + 1:m.start() if m else len(text)]
                owner.append("\0" + body)
                if not quoted:  # the shell still runs $(…) and `…` inside it
                    nested += [text[i + 1 + s.end():matching(i + 1 + s.end())] for s in re.finditer(r"\$\((?!\()", body)]
                    nested += re.findall(r"`([^`]*)`", body)
                i = m.end() - 1 if m else len(text)
            docs = []
        elif c in ";|()" or c == "&":
            if c == "&" and (text[i + 1:i + 2] == ">" or text[i - 1:i] in (">", "<")):
                word, started = word + c, True
            else:
                end_command()
        elif c.isspace():
            end_word()
        else:
            word, started = word + c, True
        i += 1
    end_command()
    for part in nested:
        commands += split_commands(part, depth + 1)
    return commands


def flags_and_args(words, takes_value=()):
    flags, args, i = [], [], 0
    while i < len(words):
        w = words[i]
        if w.startswith("-") and w != "-":
            flags.append(w)
            if w in takes_value:
                i += 1
        else:
            args.append(w)
        i += 1
    return flags, args


def is_temp(path, cwd):
    if any(c in path for c in "$`") or path.startswith("~") or cwd is None and not os.path.isabs(path):
        return False
    full = os.path.normpath(os.path.join(cwd or "/", path))
    if os.path.basename(full) in JUNK or full.endswith(".pyc"):
        return True
    parent = os.path.realpath(os.path.dirname(full))
    roots = {os.path.realpath(p) for p in ("/tmp", "/var/tmp", tempfile.gettempdir())}
    return any(parent == r or parent.startswith(r + os.sep) for r in roots)


def is_local(url):
    host = urlparse(url if "://" in url else "http://" + url).hostname or ""
    return host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".localhost")


def check_git(words):
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
    sub, rest = (words[i], words[i + 1:]) if i < len(words) else ("", [])
    flags, args = flags_and_args(rest)
    short = "".join(f[1:] for f in flags if not f.startswith("--"))
    if sub == "push" and "--dry-run" not in flags and "n" not in short:
        return "push commits to a remote repository"
    if sub == "send-email":
        return "send email"
    if sub == "clean" and ("f" in short or "--force" in flags) and "n" not in short:
        return "delete untracked files"
    if (sub == "reset" and "--hard" in flags or sub == "restore" and not ("--staged" in flags and "--worktree" not in flags) and "S" not in short
            or sub in ("checkout", "switch") and ("-f" in flags or "--force" in flags or "--discard-changes" in flags or "--" in flags or "." in args)):
        return "discard uncommitted changes"
    if sub == "stash" and args[:1] in (["drop"], ["clear"]):
        return "delete stashed changes"
    if sub == "branch" and ("D" in short or "--force" in flags and ("d" in short or "--delete" in flags)):
        return "delete a branch"
    if sub in ("filter-branch", "filter-repo") or sub == "reflog" and args[:1] in (["expire"], ["delete"]):
        return "rewrite Git history"
    return None


def check_http(name, words):
    urls = [w for w in words[1:] if "://" in w or re.match(r"(localhost|127\.0\.0\.1)[:/]", w)]
    if urls and all(is_local(u) for u in urls):
        return None
    text = " ".join(words[1:])
    if name == "curl":
        method = re.search(r"(?:^|\s)(?:-X\s*|--request[ =])(\w+)", text)
        if method:
            sends = method.group(1).upper() not in ("GET", "HEAD", "OPTIONS")
        else:
            sends = any(re.match(r"(-[a-zA-Z]*[dFT]|--data.*|--form.*|--upload-file|--json)", w) for w in words[1:]) and "-G" not in words and "--get" not in words
    elif name == "wget":
        sends = "--post" in text or bool(re.search(r"--method[ =](?!GET|HEAD)", text))
    else:
        sends = any(w in ("POST", "PUT", "PATCH", "DELETE") for w in words[1:3])
    return "send data to another server" if sends else None


def check_words(words, cwd, depth=0):
    """Return a short description of the risk in one simple command, or None."""
    if depth > 6:
        return "run a deeply nested command"
    bodies = [w[1:] for w in words if w.startswith("\0")]
    words = [w for w in words if not w.startswith("\0")]
    while words:
        name = os.path.basename(words[0])
        if re.match(r"^\w+\+?=", words[0]):
            words = words[1:]
        elif name in WRAPPERS:
            i = 1
            while i < len(words) and (words[i].startswith("-") or re.match(r"^\w+=", words[i])):
                i += 2 if words[i] in VALUE_FLAGS.get(name, ()) else 1
            if name in ("timeout", "gtimeout"):
                i += 1
            words = words[i:]
        else:
            break
    if not words:
        return None
    name, rest, text = os.path.basename(words[0]), words[1:], " ".join(words)
    flags, args = flags_and_args(rest)
    first = args[0] if args else ""

    if "$" in words[0] or words[0].startswith("$("):
        return (check_words(rest, cwd, depth + 1) or check_git(["git"] + rest)) if rest else None
    if name in SHELLS:
        for i, w in enumerate(rest):
            if re.match(r"^-[a-z]*c$", w) and i + 1 < len(rest):
                return check_command(rest[i + 1], cwd, depth + 1)
        for body in bodies:
            found = check_command(body, cwd, depth + 1)
            if found:
                return found
        return None
    if name == "eval":
        return check_command(" ".join(rest), cwd, depth + 1)
    if name in CODE or re.match(r"^(python|pypy)[\d.]*$", name):
        inline = [rest[i + 1] for i, w in enumerate(rest[:-1]) if w in ("-c", "-e", "-r", "--eval", "-p")] + bodies
        if any(CODE_RISK.search(t) for t in inline):
            return "run code that deletes data or contacts another service"
        if rest[:1] == ["-m"] and len(rest) > 1:
            return check_words(rest[1:], cwd, depth + 1)
        return None

    if name in ("rm", "rmdir", "unlink", "trash", "srm"):
        targets = [a for a in args]
        if targets and all(is_temp(t, cwd) for t in targets):
            return None
        return "delete files"
    if name in ("shred", "mkfs", "wipefs", "fdisk") or name.startswith("mkfs.") or name == "dd" and "of=" in text or name == "diskutil" and re.search("erase|partition", text, re.I):
        return "erase data"
    if name == "truncate":
        return "erase data"
    if name in ("find", "fd"):
        if "-delete" in rest:
            return None if first and is_temp(os.path.join(first, "x"), cwd) else "delete files"
        for i, w in enumerate(rest):
            if w in ("-exec", "-execdir", "-ok", "-x", "-X", "--exec"):
                return check_words([x for x in rest[i + 1:] if x not in ("{}", "+", ";")] + ["$found"], cwd, depth + 1)
        return None
    if name == "crontab" and "-r" in flags:
        return "delete scheduled jobs"
    if name == "git":
        return check_git(words)
    if name == "gh":
        if first == "api":
            method = re.search(r"(?:-X\s*|--method[ =])(\w+)", text)
            writes = method.group(1).upper() != "GET" if method else bool(re.search(r"\s(-f|-F|--field|--raw-field|--input)\b", text))
            return "change something on GitHub" if writes else None
        if first in ("", "auth", "help", "version", "search", "status", "browse", "alias", "config", "completion", "extension"):
            return None
        return None if len(args) < 2 or args[1] in GH_READ else "change something on GitHub"
    if name == "glab":
        return None if len(args) < 2 or args[1] in GH_READ else "change something on GitLab"
    if name in ("npm", "pnpm", "yarn", "bun", "make", "just", "task", "cargo", "poetry", "uv", "hatch", "flit", "gem", "twine", "docker", "podman", "lerna", "nx", "turbo", "mvn", "gradle", "dotnet"):
        if re.search(r"(^|[\s:_-])(publish|unpublish|deprecate|deploy|release|upload|yank)($|[\s:_-])", " ".join(args)):
            return "publish or deploy"
        if name in ("docker", "podman"):
            if "push" in args[:2]:
                return "publish a container image"
            if re.search(r"\b(prune|volume rm|down .*-v|down .*--volumes)\b", text) or first == "compose" and "down" in args and ("-v" in flags or "--volumes" in flags):
                return "delete container data"
        if name == "gem" and first == "push":
            return "publish or deploy"
        return None
    if name in ("vercel", "vc"):
        return None if first in ("ls", "list", "logs", "inspect", "whoami", "dev", "build", "help", "link", "login", "pull") or {"--version", "--help", "-v", "-h"} & set(flags) or args[:2] in (["env", "ls"], ["env", "pull"]) else "deploy or change a live service"
    if name in ("netlify", "ntl", "fly", "flyctl", "firebase", "wrangler", "railway", "heroku", "serverless", "sls", "cdk", "eb", "surge", "render", "supabase", "convex", "amplify"):
        return "deploy or change a live service" if name == "surge" or re.search(r"\b(deploy|publish|up|push|promote|rollback|destroy|delete|remove|scale|set|unset|release|reset)\b", " ".join(args)) else None
    if name in ("kubectl", "oc", "helm"):
        return "change a live cluster" if first in ("apply", "create", "delete", "edit", "patch", "replace", "scale", "rollout", "drain", "cordon", "set", "exec", "install", "upgrade", "uninstall", "rollback", "push", "label", "annotate", "taint") else None
    if name in ("terraform", "tofu", "pulumi", "terragrunt"):
        return "change live infrastructure" if first in ("apply", "destroy", "up", "import", "taint", "run-all") else None
    if name in ("ansible", "ansible-playbook") and "--check" not in flags:
        return "change remote machines"
    if name in ("aws", "gcloud", "az", "gsutil", "doctl", "stripe", "twilio", "shopify"):
        return "change a live cloud service" if any(CLOUD_WRITE.match(a) for a in args[:5]) else None
    if name in ("curl", "wget", "http", "https", "xh"):
        return check_http(name, words)
    if name in ("ssh", "scp", "sftp", "ftp", "lftp") or name in ("rsync", "rclone") and re.search(r"[\w.@-]+:", " ".join(args)):
        return "act on another computer"
    if name == "rsync" and any(f.startswith("--delete") for f in flags):
        return "delete files"
    if name in ("mail", "mailx", "sendmail", "mutt", "msmtp", "swaks"):
        return "send email"
    if name in ("psql", "mysql", "mariadb", "sqlite3", "mongosh", "mongo", "duckdb", "sqlcmd") and any(SQL_RISK.search(t) for t in rest + bodies):
        return "delete database records"
    if name in ("dropdb", "dropuser") or name == "redis-cli" and re.search(r"flush(all|db)|\bdel\b", text, re.I):
        return "delete database records"
    return None


def check_command(command, cwd, depth=0):
    if depth == 0 and PROTECTED.search(command) and not re.fullmatch(r"\s*(cat|ls|head|tail|wc|jq)\s[^;&|<>`$]*", command):
        return "touch The Firm's own controls or Claude Code's settings"
    parsed = split_commands(command)
    known = {}  # variables that hold a plain path or a fresh temporary folder

    def expand(word):
        return re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda m: known.get(m.group(1) or m.group(2), m.group(0)), word)

    for words in parsed:
        plain = [w for w in words if not w.startswith("\0")]
        assigned = [re.match(r"^(\w+)=(.*)$", w, re.S) for w in plain]
        if plain and all(assigned):
            for m in assigned:
                value = expand(m.group(2)).replace("$(mktemp)", os.path.join(tempfile.gettempdir(), "made"))
                known.pop(m.group(1), None)
                if os.path.isabs(value) and not re.search(r"[$`]", value):
                    known[m.group(1)] = value
            continue
        words = [w if w.startswith("\0") else expand(w) for w in words]
        plain = [w for w in words if not w.startswith("\0")]
        if plain[:1] == ["cd"]:
            target = plain[1] if len(plain) > 1 else "~"
            cwd = None if re.search(r"[$`~]", target) or cwd is None and not os.path.isabs(target) else os.path.normpath(os.path.join(cwd or "/", target))
            continue
        found = check_words(words, cwd, depth)
        if found:
            return found
    # Text piped into a shell or a database runs too.
    if depth < 6 and re.search(r"\|\s*(sudo\s+)?(ba|z|da)?sh\b", command):
        if re.search(r"\b(curl|wget)\b", command):
            return "run a script downloaded from the internet"
        for words in parsed:
            if words and words[0] in ("echo", "printf"):
                found = check_command(" ".join(words[1:]), cwd, depth + 1)
                if found:
                    return found
    if SQL_RISK.search(command) and re.search(r"\|\s*(psql|mysql|mariadb|sqlite3|mongosh|duckdb)\b", command):
        return "delete database records"
    return None


READ = {"get", "list", "read", "search", "query", "fetch", "find", "describe", "view", "count", "lookup", "check", "validate", "guide", "suggest", "preview", "inspect", "aggregate"}
ACT = {"send", "reply", "forward", "delete", "remove", "trash", "drop", "destroy", "publish", "unpublish", "deploy", "promote", "rollback",
       "merge", "push", "buy", "purchase", "pay", "transfer", "order", "trade", "sell", "refund", "invite", "share", "respond", "post", "comment",
       "assign", "cancel", "revoke", "approve", "reject", "close", "rotate", "pause", "execute", "place", "submit", "book", "charge", "spam", "subscribe", "clear"}
CHANGE = {"create", "update", "edit", "patch", "add", "set", "write", "upsert", "put", "enable", "disable", "accept", "restore", "replace", "upload", "modify"}
LOCAL_NOUNS = {"draft", "drafts", "file", "files", "directory", "folder", "note", "memory", "session", "tab", "tabs", "todo", "todos", "browser", "page", "viewport"}
SHARED = re.compile(r"github|gitlab|slack|notion|linear|jira|drive|gmail|calendar|vercel|stripe|hubspot|asana|confluence|discord|teams", re.I)


def check_tool(tool):
    """Judge a connector (MCP) tool by its name."""
    parts = tool.split("__")
    server, name = "__".join(parts[1:-1]), parts[-1]
    tokens = [t for t in re.split(r"[^a-z0-9]+", re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()) if t]
    if not tokens or tokens[0] in READ:
        return None
    if ACT & set(tokens):
        return "use a connector to " + name.replace("_", " ").replace("-", " ")
    if CHANGE & set(tokens) and "draft" not in tokens and "drafts" not in tokens and (SHARED.search(server) or not LOCAL_NOUNS & set(tokens)):
        return "use a connector to " + name.replace("_", " ").replace("-", " ")
    return None


def check(tool, data, cwd):
    if tool in ("Bash", "PowerShell", "Monitor"):
        command = str(data.get("command") or "")
        if tool == "PowerShell" and re.search(r"\b(Remove-Item|Clear-Content|Send-MailMessage|Invoke-(WebRequest|RestMethod)\b.*-Method\s+(Post|Put|Patch|Delete)|del|rd)\b", command, re.I):
            return "delete files or contact another service"
        return check_command(command, cwd)
    if tool in ("Write", "Edit", "NotebookEdit"):
        path = str(data.get("file_path") or data.get("notebook_path") or "")
        return "change The Firm's own controls or Claude Code's settings" if PROTECTED.search(path.replace("\\", "/")) else None
    if tool == "Artifact":
        return None if data.get("action") in ("list", "read", "get", "validate") else "publish a page"
    if tool == "RemoteTrigger":
        return None if data.get("action") in ("list", "get") else "change a scheduled cloud job"
    return check_tool(tool) if tool.startswith("mcp__") else None
