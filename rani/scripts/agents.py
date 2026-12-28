"""Agent yang bisa jadi worker: perintahnya dari config `agents`, pengamannya dari sini."""
import json, os, re, shlex, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

# How outbound actions are held: `ask` = a prompt in the worker's tab, `deny` = refused, Rani does it, `own` = the agent's own prompts, None = nothing holds them.
HOLD = {"claude": "ask", "droid": "deny", "agy": "own"}
READ = ["git status", "git diff", "git log", "git show", "git add", "git commit", "ls", "cat", "rg", "grep"]
OUT = ["git push", "git remote", "gh", "glab", "npm publish", "pnpm publish", "yarn publish", "docker push", "curl", "ssh", "scp", "rsync", "mattermost"]


def pick(name):
    """(name, argv) of an agent that is configured and installed."""
    name = name or core.CFG["agent"]
    known = core.CFG["agents"]
    if name not in known: raise SystemExit(f"Agent {name} tidak dikenal. Yang ada di config: {', '.join(known)}")
    argv = known[name].get("argv")
    if not argv or not all(isinstance(x, str) for x in argv): raise SystemExit(f"config agents.{name}.argv harus daftar kata, mis. [\"{name}\"]")
    if not shutil.which(core.binary(argv[0])): raise SystemExit(f"Agent {name} belum terpasang: perintah {argv[0]} tidak ditemukan")
    return name, argv


def script(name, *args): return " ".join(["python3 -I", *(shlex.quote(x) for x in (os.path.join(core.ROOT, "scripts", name), *args))])


def settings(name, item):
    """The settings file for one worker, or "" when this agent has none here."""
    if name == "claude": return os.path.join(core.ROOT, "worker-settings.json")
    if name == "droid":
        # A hook "ask" is skipped at Droid's higher autonomy levels, so the guard refuses there.
        hook = lambda command: [{"hooks": [{"type": "command", "command": command, "timeout": 30, "onFailure": "block"}]}]
        value = {"hooks": {"PreToolUse": hook(script("guard.py", "--deny", item) + " || exit 2"), "SessionStart": [{"hooks": [{"type": "command", "command": script("agents.py", "session", item), "timeout": 10}]}]}}
    elif name == "agy":
        tracker = os.path.join(core.ROOT, "scripts", "tracker.py")
        value = {"permissions": {"allow": [f"command({x})" for x in (f"python3 -I {tracker}", *READ)], "ask": [f"command({x})" for x in OUT]}}
    else: return ""
    file = os.path.join("agents", item + ".json")
    os.makedirs(core.path("agents"), exist_ok=True)
    core.write(file, value)
    return core.path(file)


def command(name, argv, **values):
    return [re.sub(r"\{(\w+)\}", lambda m: values.get(m[1], m[0]), x) for x in argv]


def session(item):
    """Droid SessionStart hook: remember which session belongs to the worker."""
    d = json.load(sys.stdin)
    with core.edit("tracker.json", {"items": {}}) as store:
        w = store["items"].get(item, {}).get("worker")
        if w and os.path.realpath(d.get("cwd") or "/") == os.path.realpath(w["worktree"]): w.update(session=d["session_id"], transcript=d.get("transcript_path"))


if __name__ == "__main__" and sys.argv[1:2] == ["session"]: session(sys.argv[2])
