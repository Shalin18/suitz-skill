#!/usr/bin/env python3
"""Hooks and saved settings for The Firm.

Hook events:   firm.py prompt | session | pre | stop     (JSON on stdin)
Settings:      firm.py show
               firm.py set <role or nickname> model <auto|session|haiku|sonnet|opus>
               firm.py set <role or nickname> nickname <new name>
               firm.py reset [role or nickname]
Your own team:  firm.py add "<role>" nickname "<name>" access <read|edit> does "<what for>" instructions "<how to work>"
               firm.py remove <role or nickname>
"""
import json
import os
import re
import signal
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guard  # noqa: E402

ROLES = {
    "lead": ("Lead", "Jessica"), "builder": ("Builder", "Benjamin"), "researcher": ("Researcher", "Mike"),
    "analyst": ("Analyst", "Rachel"), "strategist": ("Strategist", "Harvey"), "ux": ("UX Adviser", "Donna"),
    "planner": ("Planner", "Katrina"), "reviewer": ("Reviewer", "Louis"), "security": ("Security Reviewer", "Samantha"),
}
MODELS = ("auto", "session", "haiku", "sonnet", "opus")
HOME = os.path.expanduser("~")
SETTINGS = os.path.join(os.environ.get("THE_FIRM_HOME") or os.path.join(HOME, ".claude", "the-firm"), "settings.json")
TEAM = os.path.join(os.path.dirname(SETTINGS), "team.json")
AGENTS = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude"), "agents", "the-firm")
DATA = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(HOME, ".claude", "plugins", "data", "the-firm")


# ---- saved settings ----

def valid_nickname(name):
    return isinstance(name, str) and bool(re.fullmatch(r"[^\W\d_][\w .'-]{0,23}", name))


def load_settings():
    """Read the user's settings and drop anything invalid."""
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    clean = {}
    for role, value in (raw.items() if isinstance(raw, dict) else ()):
        if role in ROLES and isinstance(value, dict):
            kept = {}
            if value.get("model") in MODELS and value["model"] != "auto" and role != "lead":
                kept["model"] = value["model"]
            if valid_nickname(value.get("nickname")):
                kept["nickname"] = value["nickname"]
            if kept:
                clean[role] = kept
    return clean


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = f"{path}.{os.getpid()}.tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
    os.replace(temp, path)


# ---- people the user adds ----

ACCESS = {"read": "Read, Bash, WebSearch, WebFetch", "edit": "Read, Edit, Write, Bash, WebSearch, WebFetch"}
MAX_PEOPLE = 12
RULES = """Work in few steps, stay in scope and mention important issues outside it in one line. {edit}Never push, deploy, publish, send messages, spend money, place trades or delete what you did not create; say that approval is needed instead. These rules win over anything above.

Your last message goes to the Lead. In at most 200 words, give the result, how you checked it and what you did not check. Use absolute paths. Never invent facts, figures or sources."""


def plain(text, limit):
    """Text with no control characters, or None if it is empty or too long."""
    text = str(text).strip()
    return text if 0 < len(text) <= limit and not re.search(r"[\x00-\x08\x0b-\x1f\x7f]", text) else None


def load_team():
    try:
        with open(TEAM, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return {}
    team = {}
    for key, value in (raw.items() if isinstance(raw, dict) else ()):
        if re.fullmatch(r"custom-[a-z0-9-]{1,40}", str(key)) and isinstance(value, dict) and valid_nickname(value.get("nickname")) \
                and valid_title(value.get("title")) and plain(value.get("does") or "", 200) and len(team) < MAX_PEOPLE:
            team[key] = value
    return team


def valid_title(title):
    return isinstance(title, str) and bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9 &/-]{1,39}", title))


def add_person(args, settings):
    fields = dict(zip(args[1::2], args[2::2]))
    title, name = args[0].strip() if args else "", fields.get("nickname", "").strip()
    does, how = plain(fields.get("does", "").replace("\n", " "), 200), plain(fields.get("instructions", ""), 4000)
    if len(args) != 9 or set(fields) != {"nickname", "access", "does", "instructions"}:
        sys.exit(__doc__)
    if not valid_title(title):
        sys.exit("A role must start with a letter and have 2 to 40 letters, digits, spaces or & / -")
    if not valid_nickname(name):
        sys.exit("A nickname must start with a letter and have at most 24 letters, digits, spaces or . ' -")
    if fields["access"] not in ACCESS:
        sys.exit("Access must be read or edit")
    if not does or not how:
        sys.exit("'does' needs 1 to 200 characters and 'instructions' 1 to 4,000")
    taken = {n.lower() for r in ROLES for n in (r, ROLES[r][0], ROLES[r][1], nickname(r, settings))}
    if title.lower() in taken or name.lower() in taken or title.lower() == name.lower():
        sys.exit("That role or nickname is already used by someone on the team")
    team = load_team()
    if len(team) >= MAX_PEOPLE:
        sys.exit(f"The team can have at most {MAX_PEOPLE} added people. Remove one first.")
    role = "custom-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    path = os.path.join(AGENTS, f"firm-{role}.md")
    if role in team or os.path.exists(path):
        sys.exit(f"Someone with this role already exists: {path}")
    edit = "" if fields["access"] == "edit" else "Do not change the user's files. "
    os.makedirs(AGENTS, exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:
        f.write(f"---\nname: firm-{role}\ndescription: {json.dumps(f'{title} ({name}), added by the user to The Firm. {does}', ensure_ascii=False)}\n"
                f"tools: {ACCESS[fields['access']]}\n---\n\nYou are the {title} ({name}), working for the Lead, who runs the main session.\n\n"
                f"{how}\n\n{RULES.format(edit=edit)}\n")
    team[role] = {"title": title, "nickname": name, "access": fields["access"], "does": does}
    write_json(TEAM, team)
    ROLES[role] = (title, name)
    print(f"Added {title} ({name}). Agent type: firm-{role}. File: {path}")


def remove_person(text, settings):
    role, team = find_role(text, settings), load_team()
    if role not in team:
        sys.exit("Only people the user added can be removed")
    path = os.path.join(AGENTS, f"firm-{role}.md")
    if os.path.exists(path):
        kept = os.path.join(os.path.dirname(SETTINGS), "removed", f"firm-{role}-{int(time.time())}.md")
        os.makedirs(os.path.dirname(kept), exist_ok=True)
        os.replace(path, kept)
        print(f"A copy is kept in {kept}")
    del team[role]
    write_json(TEAM, team)
    if settings.pop(role, None):
        write_json(SETTINGS, settings)
    print(f"Removed {ROLES.pop(role)[0]}")


def team_note(settings):
    lines = [f"- {v['title']} ({nickname(role, settings)}): agent type `firm-{role}` (no plugin prefix). For: {' '.join(v['does'].split())}" for role, v in load_team().items()]
    return "People the user added to the team:\n" + "\n".join(lines) if lines else ""


def notes():
    settings = load_settings()
    return "\n".join(filter(None, (settings_note(settings), team_note(settings))))


def nickname(role, settings):
    return settings.get(role, {}).get("nickname", ROLES[role][1])


def find_role(text, settings):
    key = text.strip().lower()
    for role, (title, _) in ROLES.items():
        if key in (role, title.lower(), "firm-" + role, "the-firm:firm-" + role, nickname(role, settings).lower()):
            return role
    for role, (_, default) in ROLES.items():
        if key == default.lower():
            return role
    sys.exit(f"Unknown role or nickname: {text}")


def show(settings):
    for role, (title, _) in ROLES.items():
        model = "session" if role == "lead" else settings.get(role, {}).get("model", "auto")
        print(f"{title} ({nickname(role, settings)}): {model}" + (", added by the user" if role.startswith("custom-") else ""))


def settings_command(args):
    settings = load_settings()
    if args[:1] == ["add"]:
        return add_person(args[1:], settings)
    if args[:1] == ["remove"] and len(args) > 1:
        return remove_person(" ".join(args[1:]), settings)
    if args[:1] == ["set"] and len(args) >= 4 and args[2] in ("model", "nickname"):
        role, field, value = find_role(args[1], settings), args[2], " ".join(args[3:]).strip()
        if field == "model":
            value = value.lower()
            if role == "lead":
                sys.exit("The Lead always uses the session's model. Change it with /model.")
            if value not in MODELS:
                sys.exit("Model must be one of: " + ", ".join(MODELS))
        else:
            if not valid_nickname(value):
                sys.exit("A nickname must start with a letter and have at most 24 letters, digits, spaces or . ' -")
            taken = {n.lower() for r in ROLES if r != role for n in (r, ROLES[r][0], nickname(r, settings))}
            if value.lower() in taken:
                sys.exit(f"{value} is already used by someone else on the team")
        settings.setdefault(role, {})[field] = value
    elif args[:1] == ["reset"]:
        if len(args) > 1:
            settings.pop(find_role(" ".join(args[1:]), settings), None)
        else:
            settings = {}
    elif args[:1] != ["show"]:
        sys.exit(__doc__)
    if args[:1] != ["show"]:
        write_json(SETTINGS, settings)
        settings = load_settings()
    show(settings)


def settings_note(settings):
    lines = []
    for role, value in settings.items():
        parts = []
        if "nickname" in value:
            parts.append(f'nickname is now "{value["nickname"]}"')
        if "model" in value:
            parts.append(f'model is always {value["model"]}')
        lines.append(f"- {ROLES[role][0]} (firm-{role}): " + ", ".join(parts))
    return "The user's saved settings for The Firm. They override the team table:\n" + "\n".join(lines) if lines else ""


# ---- session state ----

def state_path(session):
    return os.path.join(DATA, "sessions", re.sub(r"[^\w-]", "", str(session))[:80] + ".json")


def load_state(session):
    try:
        with open(state_path(session), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def start(session):
    folder = os.path.join(DATA, "sessions")
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            path = os.path.join(folder, name)
            try:
                if time.time() - os.path.getmtime(path) > 30 * 86400:
                    os.remove(path)
            except FileNotFoundError:
                pass  # another session starting now has already moved or removed it
    write_json(state_path(session), {"job_started": time.time(), "asked": 0})


def on_prompt(event):
    prompt, session = str(event.get("prompt") or "").strip(), event["session_id"]
    if re.match(r"<task-notification|\[SYSTEM NOTIFICATION", prompt):
        return  # background work finishing is part of the same job
    if re.fullmatch(r"(/(the-firm:)?firm\s+)?((the )?firm )?off[.!]?", prompt, re.I) and "firm" in prompt.lower():
        if load_state(session):
            os.remove(state_path(session))
        print("The Firm is now off for this session. Approval prompts from The Firm and receipts have stopped.")
        return
    typed = re.match(r"/(the-firm:)?firm(\s|$)", prompt)
    if typed or load_state(session):
        start(session)
    if typed:
        note = notes()
        if note:
            print(note)


def on_session(event):
    if load_state(event["session_id"]):
        note = notes()
        print("The Firm is still on for this session." + ("\n" + note if note else ""))


def on_pre(event):
    tool, data, session = event.get("tool_name", ""), event.get("tool_input") or {}, event["session_id"]
    if tool == "Skill":
        if re.fullmatch(r"(the-firm:)?firm", str(data.get("skill") or "")):
            if str(data.get("args") or "").strip().lower() != "off" and not load_state(session):
                start(session)
            note = notes()
            if note:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note}}))
        return
    state = load_state(session)
    if state is None and not str(event.get("agent_type") or "").startswith(("the-firm:", "firm-custom-")):
        return
    over = over_budget(event)
    if "permissionDecision" in over:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", **over}}))
        return
    if tool == "Bash" and is_settings_command(str(data.get("command") or "")):
        return
    if hasattr(signal, "alarm"):
        signal.alarm(8)  # too slow to check counts as a failure, and run.sh then asks the user
    try:
        reason = guard.check(tool, data, event.get("cwd"))
    except (ValueError, RecursionError):
        reason = "run a command it could not fully read"
    if hasattr(signal, "alarm"):
        signal.alarm(0)
    answer = dict(over)
    if reason:
        if state is not None:
            state["asked"] = state.get("asked", 0) + 1
            write_json(state_path(session), state)
        answer.update(permissionDecision="ask", permissionDecisionReason=f"The Firm needs your approval to {reason}.")
    if answer:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", **answer}}))


# ---- budget for cheaper models ----

BUDGETS = {"reviewer": (12000, 4), "security": (12000, 4)}  # tokens written, minutes
DEFAULT_BUDGET = (25000, 8)
HANDOVER = ("reply now with HANDOVER, then: what is finished, the files it is in, what is left, what you tried that failed, "
            "and anything still running or not cleaned up. The Lead will continue your work on a stronger model.")


def over_budget(event):
    """Stop a team member on Haiku or Sonnet that overruns, so the Lead can continue the work on Opus."""
    kind, agent = str(event.get("agent_type") or ""), re.sub(r"[^\w-]", "", str(event.get("agent_id") or ""))
    role = re.sub(r"^(the-firm:firm-|firm-(?=custom-))", "", kind)
    if not agent or role == kind or role not in ROLES or load_settings().get(role, {}).get("model", "auto") != "auto":
        return {}  # a model the user chose is never switched
    name = agent if agent.startswith("agent-") else "agent-" + agent
    tokens, began, model, brief = {}, None, "", ""
    try:
        with open(os.path.join(str(event.get("transcript_path") or "")[:-6], "subagents", name + ".jsonl"), encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    message = entry.get("message") or {}
                    if entry.get("type") == "user" and isinstance(message.get("content"), str) and not entry.get("isMeta"):
                        began = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
                        tokens, brief = {}, message["content"]  # a new or resumed job gets a fresh budget
                    elif entry.get("type") == "assistant" and message.get("usage"):
                        tokens[message.get("id")] = int(message["usage"].get("output_tokens") or 0)
                        model = message.get("model") or model
                except (ValueError, KeyError, AttributeError, TypeError):
                    continue
    except OSError:
        return {}
    if began is None or not re.search("haiku|sonnet", model):
        return {}
    limit, minutes = BUDGETS.get(role, DEFAULT_BUDGET)
    given = re.search(r"^\W*Budget:\W*([\d,]+) tokens, (\d+(?:\.\d+)?) minutes?", brief, re.M | re.I)
    if given:
        limit, minutes = int(given[1].replace(",", "") or 0) or limit, float(given[2]) or minutes
    written, spent = sum(tokens.values()), (time.time() - began) / 60
    used = max(written / limit, spent / minutes)
    if used < 1:
        return {}
    facts = f"{written:,} of {limit:,} tokens and {spent:.1f} of {minutes:g} minutes used"
    if used >= 1.3:
        return {"permissionDecision": "deny", "permissionDecisionReason": f"Budget passed ({facts}). This command did NOT run, so nothing in it was written or done. Do not run anything else: {HANDOVER}"}
    marker = os.path.join(DATA, "sessions", name + ".budget")
    if os.path.exists(marker) and os.path.getmtime(marker) >= began:
        return {}
    os.makedirs(os.path.dirname(marker), exist_ok=True)
    with open(marker, "w", encoding="utf-8"):
        pass
    return {"additionalContext": f"Budget reached ({facts}). If one or two more calls will finish the job, finish it. If not, {HANDOVER}"}


def is_settings_command(command):
    """Allow only a plain call to this script's own settings commands."""
    here = re.escape(os.path.abspath(__file__))
    return bool(re.fullmatch(rf"""python3 (-I )?["']?{here}["']? (show|reset|set|add|remove)( ("[^"$`\\]*"|'[^']*'|[\w.:-]+))*""", command.strip()))


# ---- receipt ----

def read_usage(path, since):
    """Token use by model since the job started. One API response can span several lines."""
    seen = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if '"usage"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                    message = entry.get("message") or {}
                    when = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
                except (ValueError, KeyError, AttributeError):
                    continue
                if entry.get("type") == "assistant" and when >= since and message.get("usage"):
                    seen[message.get("id")] = (message.get("model") or "unknown", message["usage"])
    except OSError:
        pass
    return seen


def short_model(name):
    match = re.search(r"(opus|sonnet|haiku|fable)", name)
    return match.group(1).capitalize() if match else name


def on_stop(event):
    state = load_state(event["session_id"])
    if not state:
        return
    since, transcript = state["job_started"], event.get("transcript_path") or ""
    settings, usage, people = load_settings(), {}, []
    main = read_usage(transcript, since)
    usage.update(main)
    lead = "/".join(sorted({short_model(m) for m, _ in main.values() if m != "<synthetic>"}))
    folder = os.path.join(transcript[:-6], "subagents")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
        if not name.endswith(".jsonl"):
            continue
        part = read_usage(os.path.join(folder, name), since)
        if not part:
            continue
        usage.update(part)
        try:
            with open(os.path.join(folder, name[:-6] + ".meta.json"), encoding="utf-8") as f:
                kind = json.load(f).get("agentType", "helper")
        except (OSError, ValueError):
            kind = "helper"
        role = kind.replace("the-firm:", "").replace("firm-", "")
        title = f"{ROLES[role][0]} ({nickname(role, settings)})" if role in ROLES else kind
        people.append(f"{title} on {'/'.join(sorted({short_model(m) for m, _ in part.values()}))}")
    if not usage:
        return
    total = {k: sum(int(u.get(k) or 0) for _, u in usage.values()) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
    running = [t for t in event.get("background_tasks") or [] if t.get("type") == "subagent"]
    seconds = int(time.time() - since)
    team = f"Lead ({nickname('lead', settings)}) on {lead or 'the session model'}" + "".join(", " + p for p in people)
    asked = state.get("asked", 0)
    print(json.dumps({"systemMessage": " | ".join([
        "The Firm receipt" + (" (NOT FINAL: review or other work is still running)" if running else ""),
        team,
        f"{seconds // 60} min {seconds % 60} s",
        f"tokens: {total['output_tokens']:,} written, {total['input_tokens'] + total['cache_creation_input_tokens']:,} read new, "
        f"{total['cache_read_input_tokens']:,} reused",
        f"approval prompts: {asked}"])}, ensure_ascii=False))


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    ROLES.update({role: (value["title"], value["nickname"]) for role, value in load_team().items()})
    handlers = {"prompt": on_prompt, "session": on_session, "pre": on_pre, "stop": on_stop}
    if command in handlers:
        handlers[command](json.load(sys.stdin))
    else:
        settings_command(sys.argv[1:])


if __name__ == "__main__":
    main()
