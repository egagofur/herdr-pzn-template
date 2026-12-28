#!/usr/bin/env python3
"""Pasang, perbarui, periksa, atau lepas template Rani untuk Herdr. Hanya pustaka standar Python; tidak butuh sudo dan tidak mengunduh apa pun."""
import argparse, datetime, hashlib, json, os, re, shlex, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Shipped Herdr mods copied at install time so their icons match. The originals are never touched.
SKIN = {"sheet-side": "rani-side", "sheet-pane": "rani-pane", "files": "rani-files", "changes": "rani-changes"}
EDITOR = ("jsconfig.json", "gpui-kit.d.ts")  # Herdr writes these itself in every mod folder
sha = lambda b: hashlib.sha256(b).hexdigest()
full = lambda p: os.path.abspath(os.path.expanduser(p))


def read(p):
    with open(p, "rb") as f: return f.read()


def load(p, default):
    try: return json.loads(read(p))
    except FileNotFoundError: return default


def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".rani-tmp"
    with open(tmp, "wb") as f: f.write(data)
    if os.path.exists(p): shutil.copymode(p, tmp)
    os.replace(tmp, os.path.realpath(p))


def dump(v): return (json.dumps(v, ensure_ascii=False, indent=2) + "\n").encode()


def tree(src, dst):
    out = {}
    for d, dirs, files in os.walk(src):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for f in files:
            if f in (".DS_Store", *EDITOR): continue
            p = os.path.join(d, f)
            out[os.path.join(dst, os.path.relpath(p, src))] = read(p)
    return out


def plan(home, rani):
    """Every managed file and its content."""
    files = tree(os.path.join(HERE, "rani"), rani)
    for local in ("config.json", "worker-settings.json", "rani-settings.json"): files.pop(os.path.join(rani, local), None)
    files = {p: b for p, b in files.items() if not p.startswith(os.path.join(rani, "data") + os.sep)}
    files.update(tree(os.path.join(HERE, "herdr", "mods", "rani"), os.path.join(home, "mods", "rani")))
    files[os.path.join(home, "mods", "rani", "local.js")] = f"// Written by install.py: Rani's folder on this computer.\nexport const ROOT = {json.dumps(rani, ensure_ascii=False)};\n".encode()
    script = lambda name: f"python3 -I {shlex.quote(os.path.join(rani, 'scripts', name))}"
    hook = lambda command, seconds, **match: [{**match, "hooks": [{"type": "command", "command": command, "timeout": seconds}]}]
    # Only exit code 2 blocks a call, so any failure to start the guard is turned into one.
    guard = hook(script("guard.py") + " || exit 2", 30, matcher="Bash|Monitor|PowerShell|mcp__.*")
    files[os.path.join(rani, "rani-settings.json")] = dump({"hooks": {"PreToolUse": guard}})
    files[os.path.join(rani, "worker-settings.json")] = dump({"hooks": {"PreToolUse": guard, "PermissionRequest": hook(script("izin.py"), 5)}})
    layout = read(os.path.join(HERE, "herdr", "layouts", "rani.json")).decode()
    for src, dst in SKIN.items():
        folder = os.path.join(home, "mods", src)
        if not os.path.isfile(os.path.join(folder, "main.js")): continue  # keep Herdr's own mod in the layout
        for p, b in tree(folder, os.path.join(home, "mods", dst)).items():
            if p.endswith(".svg"): continue
            if p.endswith(".js"):
                b = re.sub(r"mods/(?:workspace-chrome|pane|files|changes)/(?=[^\s\"'`]*\.svg|\$\{)", "mods/rani/icons/", b.decode()).replace(f'mod: "{src}"', f'mod: "{dst}"').encode()
            files[p] = b
        layout = layout.replace(f'"mod": "{src}"', f'"mod": "{dst}"')
    files[os.path.join(home, "layouts", "rani.json")] = layout.encode()
    files[os.path.join(home, "themes", "rani.json")] = read(os.path.join(HERE, "herdr", "themes", "rani.json"))
    return files


def old_workers():
    """The worker limit that installs before laptop modes picked by themselves."""
    try: gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except (ValueError, OSError): return 5
    return 5 if gb < 12 else 10 if gb < 30 else 20


def find(name):
    local = full("~/.local/bin/" + name)
    return local if os.path.exists(local) else shutil.which(name)


def check(home):
    ok = True
    for name, need, why in [("claude", True, "Rani dan worker"), ("git", True, "worktree worker"), ("herdr-app", True, "aplikasi desktop Herdr"), ("hc", True, "herdr-core, pengirim pesan antar tab"),
                            ("gh", False, "PR/issue GitHub"), ("glab", False, "PR/issue GitLab"), ("mattermost", False, "adapter Mattermost")]:
        p = find(name); ok &= bool(p) or not need
        print(f"{'ok   ' if p else 'KURANG' if need else '-    '} {name:<11} {why}{'' if need else ' (opsional)'}")
    if not os.path.isdir(os.path.join(home, "mods")): print(f"KURANG {home}/mods belum ada: buka aplikasi Herdr sekali dulu"); ok = False
    if sys.version_info < (3, 9): print("KURANG Python 3.9 atau lebih baru"); ok = False
    return ok


def doctor(home, state):
    """Look at an existing install and say what to do about each problem. Changes nothing."""
    rows = []
    def add(ok, text, fix=""): rows.append(ok); print(f"{'ok   ' if ok else 'PERLU'} {text}" + (f"\n      -> {fix}" if fix and not ok else ""))
    def run(*cmd, **k):
        try: return subprocess.run(cmd, capture_output=True, text=True, timeout=30, **k)
        except (OSError, subprocess.TimeoutExpired) as e: return subprocess.CompletedProcess(cmd, 1, "", str(e))
    add(check(home), "program yang dibutuhkan", "pasang yang bertanda KURANG di atas")
    add(bool(state), "template terpasang", "jalankan python3 install.py")
    if not state: return False
    rani, known = state["rani_home"], state["files"]
    gone = [f for f in known if not os.path.exists(f)]
    mine = [f for f in known if os.path.exists(f) and sha(read(f)) != known[f]]
    want = plan(home, rani)
    old = [f for f, b in want.items() if known.get(f) != sha(b)]
    add(not gone, f"file lengkap ({len(known)})", f"{len(gone)} hilang, mis. {gone[0] if gone else ''}. Jalankan python3 install.py")
    add(not old, "sama dengan versi di folder ini", "ada pembaruan atau Herdr berubah. Jalankan python3 install.py")
    if mine: print(f"-     {len(mine)} file kamu ubah sendiri; install berikutnya membackupnya dulu: " + ", ".join(os.path.relpath(f, rani if f.startswith(rani + os.sep) else home) for f in mine[:5]))
    try: cfg = {**json.loads(want[os.path.join(rani, "config.example.json")]), **load(os.path.join(rani, "config.json"), {})}
    except ValueError as e: add(False, "config.json terbaca", f"perbaiki JSON-nya: {e}"); return False
    lost = [r for r in cfg["repo_roots"] if not os.path.isdir(full(r))]
    add(not lost, "folder repo di config ada", f"tidak ada: {', '.join(lost)}. Ubah repo_roots di {rani}/config.json")
    # The guard is what holds pushes and messages, so try it for real, exactly as Claude Code would.
    hook = json.loads(want[os.path.join(rani, "rani-settings.json")])["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    ask = lambda command: run("/bin/sh", "-c", hook, input=json.dumps({"tool_name": "Bash", "cwd": rani, "tool_input": {"command": command}}))
    add('"ask"' in ask("git push origin main").stdout and not ask("git status").stdout, "pengaman aksi keluar bekerja", "jalankan python3 install.py; tanpa ini Rani dan worker tidak bisa menjalankan perintah")
    app = find("herdr-app")
    if app and home == full("~/.config/herdr-app"):
        r = run(app, "check", os.path.join(home, "mods", "rani")); add(r.returncode == 0, "mod Rani lolos cek Herdr", (r.stdout + r.stderr).strip()[:300])
        r = run(app, "status")
        try: errors = json.loads(r.stdout).get("errors")
        except ValueError: add(False, "Herdr berjalan", "buka aplikasi Herdr")
        else: add(not errors, "Herdr tanpa error", str(errors)[:300] + ". Coba: herdr-app do app.restart")
    if cfg["github"]: add(run("gh", "auth", "status", "--hostname", "github.com").returncode == 0, "login GitHub", "gh auth login")
    for host in cfg["gitlab_hosts"]: add(run("glab", "auth", "status", "--hostname", host).returncode == 0, f"login {host}", f"glab auth login --hostname {host}")
    for name, a in cfg["adapters"].items():
        if a.get("enabled"): r = run(sys.executable, "-I", os.path.join(rani, "scripts", "adapter.py"), "check", name); add(r.returncode == 0, f"adapter {name}", (r.stdout + r.stderr).strip()[:300])
    return all(rows)


def statusline(rani, state, on):
    path = full(os.path.join(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude"), "settings.json"))
    cfg = load(path, {})
    now, ours = cfg.get("statusLine"), state.get("statusline")
    if on:
        if ours and now == ours["set"]: return
        base = f"python3 -I {shlex.quote(os.path.join(rani, 'scripts', 'usage.py'))}"
        old = (now or {}).get("command")
        new = {**(now or {}), "type": "command", "command": f"{base} --then {shlex.quote(old)}" if old else base}
        cfg["statusLine"] = new
        state["statusline"] = {"before": now, "set": new}
    else:
        if not ours or now != ours["set"]: return
        if ours["before"]: cfg["statusLine"] = ours["before"]
        else: cfg.pop("statusLine", None)
        state.pop("statusline")
    if os.path.exists(path): shutil.copy2(path, path + ".bak-rani")
    save(path, dump(cfg))
    print("status line Claude Code", "dipasang (yang lama tetap tampil)" if on else "dikembalikan")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rani-home", help="folder Rani (bawaan: ~/rani)")
    p.add_argument("--herdr-home", default="~/.config/herdr-app")
    p.add_argument("--repo-root", action="append", help="folder tempat repo kamu; boleh berulang")
    p.add_argument("--max-workers", type=int)
    p.add_argument("--github", action=argparse.BooleanOptionalAction, help="tampilkan PR/issue GitHub lewat gh")
    p.add_argument("--gitlab-host", action="append", help="mis. gitlab.com; boleh berulang, lewat glab")
    p.add_argument("--statusline", action="store_true", help="catat biaya dan limit Claude lewat status line (mengubah ~/.claude/settings.json)")
    p.add_argument("--check", action="store_true", help="cek kebutuhan saja")
    p.add_argument("--laptop", choices=["auto", "orang-have", "programmer-gaji-umr"], help="mode RAM; auto = dari RAM komputer")
    p.add_argument("--doctor", action="store_true", help="periksa hasil pasang dan beri saran, tanpa mengubah apa pun")
    p.add_argument("--dry-run", action="store_true", help="tampilkan yang akan berubah, tanpa menulis")
    p.add_argument("--uninstall", action="store_true")
    a = p.parse_args()
    home = full(a.herdr_home)
    if a.check: raise SystemExit(0 if check(home) else 1)

    record = os.path.join(home, "rani-install.json")
    state = load(record, {})
    if a.doctor: raise SystemExit(0 if doctor(home, state) else 1)
    rani = full(a.rani_home or state.get("rani_home") or "~/rani")
    if state and rani != state["rani_home"]: raise SystemExit(f"Sudah terpasang di {state['rani_home']}. Jalankan --uninstall dulu untuk pindah folder.")
    if a.uninstall and not state: raise SystemExit("Belum terpasang.")
    if not a.uninstall and not os.path.isdir(os.path.join(home, "mods")): raise SystemExit(f"{home}/mods belum ada. Buka aplikasi Herdr sekali dulu.")
    known, want = state.get("files", {}), {} if a.uninstall else plan(home, rani)

    backup = os.path.join(home, "backups", "rani-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    write = [f for f, b in want.items() if not os.path.exists(f) or read(f) != b]
    gone = [f for f in known if f not in want and os.path.exists(f)]
    # Anything here that the last install didn't write is the person's: copy it away first.
    keep = [f for f in write + gone if os.path.exists(f) and known.get(f) != sha(read(f))]
    if a.dry_run:
        for f in write: print("tulis ", f)
        for f in gone: print("hapus ", f)
        for f in keep: print("backup", f)
        print(f"{len(write)} ditulis, {len(gone)} dihapus, {len(keep)} dibackup. Belum ada yang diubah."); return
    for f in keep:
        dst = os.path.join(backup, os.path.relpath(f, "/")); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(f, dst)
    if a.uninstall:
        app = find("herdr-app")
        if app and home == full("~/.config/herdr-app"): subprocess.run([app, "do", "layout.switch", '{"name":"main"}'], capture_output=True)
        job = os.path.join(rani, "scripts", "notify.py")
        if os.path.exists(job): subprocess.run([sys.executable, "-I", job, "disable"])  # its launchd job points at files removed below
    for f in write: save(f, want[f])
    if a.uninstall:  # Herdr's own editor hints in our mod folders
        gone += [f for f in (os.path.join(home, "mods", m, x) for m in ("rani", *SKIN.values()) for x in EDITOR) if os.path.exists(f)]
    for f in gone:
        os.remove(f); d = os.path.dirname(f)
        while d not in (home, rani) and os.path.isdir(d) and not os.listdir(d): os.rmdir(d); d = os.path.dirname(d)
    if keep: print("Backup file lama:", backup)

    if a.uninstall:
        statusline(rani, state, False)
        os.remove(record)
        print(f"Dilepas. Data dan config Rani tetap ada di {rani}."); return

    path = os.path.join(rani, "config.json")
    cfg = load(path, None)
    if cfg is None:
        cfg = json.loads(want[os.path.join(rani, "config.example.json")])
    elif "laptop" not in cfg and cfg.get("max_workers") == old_workers(): cfg["max_workers"] = None  # was not the user's choice
    cfg.setdefault("laptop", "auto")
    if a.laptop: cfg.update(laptop=a.laptop, max_workers=None)
    if a.repo_root: cfg["repo_roots"] = a.repo_root
    if a.max_workers: cfg["max_workers"] = a.max_workers
    if a.github is not None: cfg["github"] = a.github
    if a.gitlab_host: cfg["gitlab_hosts"] = a.gitlab_host
    save(path, dump(cfg))
    os.makedirs(os.path.join(rani, "data"), exist_ok=True)
    state.update(rani_home=rani, files={f: sha(b) for f, b in want.items()})
    if a.statusline: statusline(rani, state, True)
    save(record, dump(state))
    print(f"Terpasang. Rani: {rani} · {len(write)} file ditulis")
    print(subprocess.run([sys.executable, "-I", os.path.join(rani, "scripts", "laptop.py"), "status"], capture_output=True, text=True).stdout.strip())


main()
