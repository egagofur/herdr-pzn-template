"""Jalankan dan tutup worker: sesi Claude Code sendiri, di worktree dan tab Herdr sendiri."""
import argparse, json, os, re, sys, time, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from tracker import EMPTY

BRIEF = """Kamu worker untuk item {id}. Tugas ini dari {boss} lewat {rani} (koordinator, sesi `{rani}`).

TUGAS:
{task}

CARA KERJA:
1. Ikuti CLAUDE.md, AGENTS.md, README, dan skill di repo ini. CLAUDE.md milik {rani} tidak berlaku untukmu. Kerja hanya di worktree ini; jangan ubah folder utama repo atau repo lain.
2. Kalau sebuah aksi butuh izin, minta saja: {boss} menjawabnya langsung di tab-mu di Herdr.
3. Push biasa ke branch-mu sendiri (`git push -u origin {branch}`) boleh tanpa tanya. Yang lain yang sampai ke orang lain (push ke branch lain, force push, PR/MR, merge, issue, komentar, publish, upload, deploy, kirim dokumen) dan migrasi database menunggu izin {boss} yang diteruskan {rani}, satu izin untuk satu aksi. Pengaman akan memunculkan konfirmasi di tab ini; jangan mencari jalan lain untuk menghindarinya.
4. Catat status di tracker setiap ganti langkah (mulai, test lolos/gagal, butuh keputusan, selesai), juga waktu {boss} memberi instruksi langsung di tab-mu:
   python3 -I {root}/scripts/tracker.py progress {id} "<apa yang sedang/baru terjadi>" --phase <build|ship> --next "<apa berikutnya, nunggu siapa>"
   - build = mengerjakan dan mengecek; ship = PR, CI, merge, publish, atau kirim.
   - Semua yang menunggu {boss} wajib memakai --decision "<pertanyaannya>". Tanpa itu kartunya tidak masuk kolom PERLU DIJAWAB.
   - Selesai atau butuh keputusan: tambah --report "<2-3 baris ringkasan>". Lanjut kerja lagi: --status working.
   - Satu baris, pendek, tanpa token/secret. Hanya item {id}; status done/dropped urusan {rani}.
5. Kalau butuh keputusan, kirim ke `{rani}` lewat SendMessage: apa pilihannya dan rekomendasimu.
6. Kalau selesai, kirim ke `{rani}` lewat SendMessage: item, hasilnya di mana (branch dan SHA, sudah di-push atau belum), file yang berubah, test/cek beserta hasilnya, yang tidak bisa diverifikasi, dan keputusan yang dibutuhkan.
Kalau SendMessage tidak tersedia, cukup tracker.py dengan --report."""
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

    session, boss = str(uuid.uuid4()), core.CFG["boss"]
    task = a.task or STANDBY.format(boss=boss)
    brief = BRIEF.format(id=a.id, boss=boss, rani=core.CFG["coordinator"], root=core.ROOT, task=task, branch=branch)
    settings = os.path.join(core.ROOT, "worker-settings.json")
    app("tab.new", {"name": tab, "space": space, "folder": tree, "focus": False,
                    "argv": ["claude", "--name", tab, "--session-id", session, "--settings", settings], "task": brief})
    term = None
    for _ in range(30):
        term = core.find_terminal(tab)
        if term: break
        time.sleep(0.5)
    if not term: raise SystemExit("Tab dibuat, tapi terminalnya tidak muncul dalam 15 detik")
    worker = {"name": tab, "terminal": term["address"], "session": session, "worktree": tree, "branch": branch, "base": base, "started": core.now()}
    with core.edit("tracker.json", EMPTY) as store:
        new = a.id not in store["items"]
        it = store["items"].setdefault(a.id, {"id": a.id, "phase": "build", "next": "", "decision": "", "report": "", "created": core.now()})
        if new: core.log(it, "added", a.title)
        it.update(title=a.title, repo=repo, status="working", brief=task, worker=worker)
        it.pop("closed_at", None)
        core.log(it, "worker", json.dumps(worker, ensure_ascii=False))
    sha = git(tree, "rev-parse", "--short", "HEAD").stdout.strip()
    print(json.dumps({"worker": tab, "terminal": term["address"], "worktree": tree, "branch": branch, "base": f"{ref} ({sha})", "fetched": fetched,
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
    s.add_parser("stop").add_argument("id")
    s.add_parser("list"); s.add_parser("repos")
    a = p.parse_args()
    if a.cmd == "start": start(a)
    elif a.cmd == "stop": stop(a)
    elif a.cmd == "repos": repos()
    else:
        for t in live_workers(): print(t["where"].split(" / ")[1], t["address"], t.get("status", "?"), t["cwd"], sep=" | ")


main()
