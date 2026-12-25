#!/usr/bin/env python3
"""Run the benchmark: python3 benchmarks/run.py --out DIR [--run 1] [--cavecrew PLUGIN_DIR] task:contender ...

Contenders: plain (Claude Code alone), firm (this plugin), base, mid and max (its levels), cavecrew (another subagent plugin).
Each one gets the same brief, model and effort in a fresh folder, with no web access and none of your own
settings or plugins. The hidden tests stay outside that folder. This spends real usage and runs commands
without asking, inside DIR, so use a machine or folder you can afford to lose.
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = {"permits": "app.py", "papertrade": "app.py", "coldchain": "coldchain.py", "microgrid": "microgrid.py", "reconcile": "reconcile.py", "queue": "runner/queue.py"}
PROMPT = ("Build what `spec.md` in the current folder describes, with tests under `tests/` and a short `README.md`. People will rely on it, "
          "so it must be correct. Work directly in this folder on the current branch. Use only local files. Do not change `spec.md` or the example files.")


def grade(task, work):
    env = {**os.environ, "TARGET": work, "PLAIN_PYTHON": shutil.which("python3") or "python3", "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-B", f"{HERE}/tasks/{task}/hidden/test_hidden.py", "-v"], capture_output=True, text=True, env=env, timeout=1500)
    total = int(re.search(r"^Ran (\d+) test", done.stderr, re.M).group(1))
    failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", done.stderr, re.M)))
    return {"passed": total - len(failed), "total": total, "failed": failed}, done.stderr


def one(job, a):
    task, who = job.split(":")
    name = f"{task}-{who}-{a.run}"
    folder, result = os.path.join(a.out, name), os.path.join(a.out, name + ".json")
    if os.path.exists(result) or os.path.exists(os.path.join(a.out, "STOP")):
        return
    shutil.rmtree(folder, ignore_errors=True)
    work = os.path.join(folder, "work")
    shutil.copytree(f"{HERE}/tasks/{task}/brief", work)
    with open(work + "/.gitignore", "w") as f:
        f.write("__pycache__/\n*.db*\n")
    for c in (["init", "-q", "-b", "work"], ["config", "user.name", "bench"], ["config", "user.email", "bench@example.invalid"], ["add", "-A"], ["commit", "-qm", "start"]):
        subprocess.run(["git", *c], cwd=work, check=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "CAVEMAN"))}
    env["THE_FIRM_HOME"] = os.path.join(folder, "home")
    cmd = ["claude", "-p", {"firm": "/firm ", "base": "/firm base ", "mid": "/firm mid ", "max": "/firm max ", "cavecrew": "/cavecrew "}.get(who, "") + PROMPT, "--output-format", "stream-json", "--verbose", "--model", a.model,
           "--effort", a.effort, "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "bypassPermissions",
           "--disallowedTools", "WebSearch,WebFetch", "--max-budget-usd", "25"]
    if who != "plain":
        cmd += ["--plugin-dir", os.path.dirname(HERE) if who != "cavecrew" else a.cavecrew]
    began = time.time()
    with open(folder + "/log.jsonl", "w") as log:
        subprocess.run(cmd, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=3600)
    wall, last, first, agents, text = time.time() - began, {}, None, [], ""
    for line in open(folder + "/log.jsonl"):
        text += line if "hit your" in line else ""
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "result":
            last, first = d, first or round(d["duration_ms"] / 1000)
        if d.get("type") == "assistant":
            agents += [c["input"].get("subagent_type") for c in d["message"]["content"] if c["type"] == "tool_use" and c["name"] == "Agent"]
    if not last.get("total_cost_usd") or "hit your" in (last.get("result") or ""):
        open(os.path.join(a.out, "STOP"), "w").write(f"{name}: {(last.get('result') or text)[:200]}")
        print("STOPPED", name, flush=True)
        return
    score, detail = grade(task, work)
    open(folder + "/grade.txt", "w").write(detail)
    use = last["modelUsage"].values()
    out = {"task": task, "contender": who, "run": a.run, **score, "first_s": first, "final_s": round(wall), "cost_usd": round(last["total_cost_usd"], 2),
           "output_tokens": sum(u["outputTokens"] for u in use), "helpers": agents, "status": last["subtype"], "saw_hidden_tests": "hidden/test_hidden" in open(folder + "/log.jsonl").read()}
    json.dump(out, open(result, "w"), indent=1)
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True); p.add_argument("--run", type=int, default=1); p.add_argument("--cavecrew"); p.add_argument("--model", default="claude-opus-5-6")
    p.add_argument("--effort", default="medium"); p.add_argument("--at-once", type=int, default=2); p.add_argument("jobs", nargs="+")
    a = p.parse_args(); a.out = os.path.abspath(a.out); os.makedirs(a.out, exist_ok=True)
    with ThreadPoolExecutor(a.at_once) as pool:
        list(pool.map(lambda j: one(j, a), a.jobs))
