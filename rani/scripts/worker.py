"""Jalankan dan tutup worker: sesi agent sendiri (bawaan Claude Code), di worktree dan tab Herdr sendiri."""
import argparse, json, os, re, sys, time, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agents, core
from tracker import EMPTY

BRIEF = """Kamu worker untuk item {id}. Tugas ini dari {boss} lewat {rani} (koordinator, sesi `{rani}`).

TUGAS:
{task}

CARA KERJA:
1. Ikuti CLAUDE.md, AGENTS.md, README, dan skill di repo ini. CLAUDE.md milik {rani} tidak berlaku untukmu. Kerja hanya di worktree ini; jangan ubah folder utama repo atau repo lain.
{rules}
4. Catat status di tracker setiap ganti langkah (mulai, test lolos/gagal, butuh keputusan, selesai), juga waktu {boss} memberi instruksi langsung di tab-mu:
   python3 -I {root}/scripts/tracker.py progress {id} "<apa yang sedang/baru terjadi>" --phase <build|ship> --next "<apa berikutnya, nunggu siapa>"
   - build = mengerjakan dan mengecek; ship = PR, CI, merge, publish, atau kirim.
   - Semua yang menunggu {boss} wajib memakai --decision "<pertanyaannya>". Tanpa itu kartunya tidak masuk kolom PERLU DIJAWAB.
   - Selesai atau butuh keputusan: tambah --report "<2-3 baris ringkasan>". Lanjut kerja lagi: --status working.
   - Satu baris, pendek, tanpa token/secret. Hanya item {id}; status done/dropped urusan {rani}.
{report}"""
OUTBOUND = "push ke branch lain, force push, PR/MR, merge, issue, komentar, publish, upload, deploy, kirim dokumen"
PUSH = ("3. Push biasa ke branch-mu sendiri (`git push -u origin {branch}`) boleh tanpa tanya. Di GitLab, gambar bukti dari worktree ini juga boleh, satu perintah per file, path ditulis langsung, dijalankan dari worktree ini: "
        "`glab api --method POST projects/:fullpath/uploads --form 'file=@<path>'`. Cek dulu gambarnya tidak memuat token, password, atau data pribadi. ")
RULES = {
    "ask": "2. Kalau sebuah aksi butuh izin, minta saja: {boss} menjawabnya langsung di tab-mu di Herdr.\n" + PUSH + "Yang lain yang sampai ke orang lain ({outbound}) dan migrasi database menunggu izin {boss} yang diteruskan {rani}, satu izin untuk satu aksi. Pengaman akan memunculkan konfirmasi di tab ini; jangan mencari jalan lain untuk menghindarinya.",
    "deny": "2. Kalau sebuah aksi butuh izin, minta saja: {boss} menjawabnya langsung di tab-mu di Herdr.\n" + PUSH + "Yang lain yang sampai ke orang lain ({outbound}) akan ditolak pengaman. Jangan mencari jalan lain: tulis perintah persisnya di --decision, {rani} yang menjalankannya setelah {boss} setuju. Migrasi database juga menunggu izin {boss}.",
    "own": "2. Kalau sebuah aksi butuh izin, minta saja: {boss} menjawabnya langsung di tab-mu di Herdr. Jangan mengubah pengaturan izinmu sendiri.\n3. Yang sampai ke orang lain (push, {outbound}) dan migrasi database hanya dijalankan setelah {boss} menyetujuinya, satu izin untuk satu aksi.",
}
SEND = """5. Kalau butuh keputusan, kirim ke `{rani}` lewat SendMessage: apa pilihannya dan rekomendasimu.
6. Kalau selesai, kirim ke `{rani}` lewat SendMessage: {done}
Kalau SendMessage tidak tersedia, cukup tracker.py dengan --report."""
TRACK = """5. Kamu tidak punya jalur pesan langsung ke {rani}. Setiap tracker.py dengan --decision atau --report, dijalankan dari worktree ini, otomatis memberi tahu {rani}. Tulis pilihan dan rekomendasimu di --decision.
6. Kalau selesai, isi --report dengan: {done}"""
DONE = "item, hasilnya di mana (branch dan SHA, sudah di-push atau belum), file yang berubah, test/cek beserta hasilnya, yang tidak bisa diverifikasi, dan keputusan yang dibutuhkan."
STANDBY = "Worker siaga untuk repo ini. Baca README dan aturan repo, lihat kondisi git. Lalu sapa {boss} singkat di tab ini: kondisi repo dan tanya tugasnya. Jangan mengubah apa pun sebelum ada tugas."


def git(repo, *args, timeout=30):
    return core.sh(["git", "-C", repo, *args], timeout=timeout)


def live_workers():
    prefix = core.CFG["space"] + " / w-"
    return [t for t in core.terminals() if t.get("state") == "live" and (t.get("where") or "").startswith(prefix)]


def app(command, args):
    r = core.sh([core.binary("herdr-app"), "do", command, json.dumps(args)], timeout=30)
    if r.returncode or '"error"' in r.stdout:
        raise SystemExit(f"{command} gagal: {(r.stderr or r.stdout).strip()}")
    return r.stdout


def space_id():
    view = core.sh([core.binary("herdr-app"), "ls"], timeout=15)
    for s in json.loads(view.stdout).get("spaces", []):
        if s.get("name") == core.CFG["space"]: return s["id"]
    raise SystemExit(f"Space {core.CFG['space']} belum ada; jalankan scripts/start.py")


def start(a):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", a.id): raise SystemExit("id: huruf kecil, angka, dan -")
    repo = os.path.realpath(os.path.expanduser(a.repo))
    top = git(repo, "rev-parse", "--show-toplevel").stdout.strip()
    if not top: raise SystemExit(f"{repo} bukan repo git")
    if os.path.realpath(top) != repo: raise SystemExit(f"Pakai root repo: {top}")
    agent, argv, model = agents.pick(a.agent, a.model)
    hold = agents.HOLD.get(agent)
    tab = "w-" + a.id
    running = live_workers()
    if any(t["where"].endswith(" / " + tab) for t in running): raise SystemExit(f"Worker {tab} sudah jalan")
    if len(running) >= core.CFG["max_workers"]: raise SystemExit(f"Batas {core.CFG['max_workers']} worker penuh. Tutup satu dulu.")
    space = space_id()

    base = a.base or git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").stdout.strip().removeprefix("origin/") \
        or git(repo, "branch", "--show-current").stdout.strip()
    fetched = git(repo, "fetch", "--quiet", "origin", base, timeout=40).returncode == 0
    ref = "origin/" + base if git(repo, "rev-parse", "--verify", "--quiet", "origin/" + base).returncode == 0 else base
    branch, tree = "feature/" + a.id, os.path.join(repo, ".claude", "worktrees", a.id)
    if not os.path.isdir(tree):
        exclude = git(repo, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").stdout.strip()
        os.makedirs(os.path.dirname(exclude), exist_ok=True)
        known = open(exclude, encoding="utf-8").read() if os.path.exists(exclude) else ""
        if ".claude/worktrees/" not in known:
            with open(exclude, "a", encoding="utf-8") as f: f.write(("" if not known or known.endswith("\n") else "\n") + ".claude/worktrees/\n")
        exists = git(repo, "rev-parse", "--verify", "--quiet", "refs/heads/" + branch).returncode == 0
        r = git(repo, "worktree", "add", *([tree, branch] if exists else ["--no-track", "-b", branch, tree, ref]), timeout=120)
        if r.returncode: raise SystemExit("worktree gagal: " + r.stderr.strip())

    session, boss, rani = str(uuid.uuid4()), core.CFG["boss"], core.CFG["coordinator"]
    task = a.task or STANDBY.format(boss=boss)
    words = dict(boss=boss, rani=rani, branch=branch, outbound=OUTBOUND, done=DONE)
    brief = BRIEF.format(id=a.id, root=core.ROOT, task=task, rules=RULES[hold or "own"].format(**words), report=(SEND if agent == "claude" else TRACK).format(**words), **words)
    run = agents.command(agent, argv, tab=tab, session=session, settings=agents.settings(agent, a.id, model), model=model or "", worktree=tree, item=a.id)
    mcp = a.mcp or core.CFG["mode"]["mcp"]
    if agent == "claude" and not mcp: run.append("--strict-mcp-config")
    app("tab.new", {"name": tab, "space": space, "folder": tree, "focus": False, "argv": run, "task": brief})
    term = None
    for _ in range(30):
        term = core.find_terminal(tab)
        if term: break
        time.sleep(0.5)
    if not term: raise SystemExit("Tab dibuat, tapi terminalnya tidak muncul dalam 15 detik")
    worker = {"name": tab, "agent": agent, "model": model, "terminal": term["address"], "session": session if any("{session}" in x for x in argv) else None, "worktree": tree, "branch": branch, "base": base, "started": core.now()}
    with core.edit("tracker.json", EMPTY) as store:
        new = a.id not in store["items"]
        it = store["items"].setdefault(a.id, {"id": a.id, "phase": "build", "next": "", "decision": "", "report": "", "created": core.now()})
        if new: core.log(it, "added", a.title)
        it.update(title=a.title, repo=repo, status="working", brief=task, worker=worker)
        it.pop("closed_at", None)
        core.log(it, "worker", json.dumps(worker, ensure_ascii=False))
    sha = git(tree, "rev-parse", "--short", "HEAD").stdout.strip()
    if not hold: print(f"Perhatian: tidak ada pengaman aksi keluar untuk agent {agent}. Yang berlaku hanya izin bawaan agent itu.", file=sys.stderr)
    print(json.dumps({"worker": tab, "agent": agent, "model": model, "terminal": term["address"], "worktree": tree, "branch": branch, "base": f"{ref} ({sha})", "fetched": fetched,
                      "workers": f"{len(running) + 1}/{core.CFG['max_workers']}"}, ensure_ascii=False, indent=1))


def stop(a):
    """Ends the session only; the worktree and its branch stay."""
    t = core.find_terminal("w-" + a.id)
    if not t: raise SystemExit(f"Worker w-{a.id} tidak jalan")
    r = core.sh([core.binary("hc"), "kill", t["address"]])
    if r.returncode: raise SystemExit(r.stderr.strip())
    with core.edit("tracker.json", EMPTY) as store:
        if a.id in store["items"]: core.log(store["items"][a.id], "stopped", "sesi worker ditutup; worktree dan branch tetap ada")
    print("ditutup", a.id)


def repos():
    for root in core.CFG["repo_roots"]:
        root = os.path.expanduser(root)
        for d, dirs, _ in os.walk(root):
            if os.path.exists(os.path.join(d, ".git")):
                print(d); dirs[:] = []
            elif d[len(root):].count(os.sep) >= 3: dirs[:] = []
            else: dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "vendor")]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("start"); a.add_argument("id"); a.add_argument("--repo", required=True); a.add_argument("--title", required=True)
    a.add_argument("--task", help="brief lengkap; kosong = worker siaga"); a.add_argument("--base")
    a.add_argument("--mcp", action="store_true", help="nyalakan server MCP walau mode laptop mematikannya")
    a.add_argument("--agent", help="dari config `agents`: " + ", ".join(core.CFG["agents"]))
    a.add_argument("--model", help="model agent itu, mis. deepseek-v4.1-flash-1017 untuk droid; kosong = dari config")
    s.add_parser("stop").add_argument("id")
    s.add_parser("list"); s.add_parser("repos")
    a = p.parse_args()
    if a.cmd == "start": start(a)
    elif a.cmd == "stop": stop(a)
    elif a.cmd == "repos": repos()
    else:
        for t in live_workers(): print(t["where"].split(" / ")[1], t["address"], t.get("status", "?"), t["cwd"], sep=" | ")


main()
