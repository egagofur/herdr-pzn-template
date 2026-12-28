"""Nama koordinator: tab, sesi Claude, dan semua teks di board mengikutinya. Folder dan perintah `rani.*` tetap."""
import argparse, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core


def slug(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")
    if not s or len(s) > 24 or s.startswith("w-"): raise SystemExit("Nama: 1-24 huruf atau angka, dan tidak diawali \"w-\" (itu untuk worker)")
    return s


def change(text):
    old, new = core.CFG["coordinator"], slug(text)
    if new == old: print("Namanya sudah " + core.CFG["name"]); return
    tab = lambda t: (t.get("where") or "").removeprefix(core.CFG["space"] + " / ") if t.get("state") == "live" else ""
    tabs = {tab(t): t for t in core.terminals() if (t.get("where") or "").startswith(core.CFG["space"] + " / ")}
    if new in tabs: raise SystemExit(f"Sudah ada tab bernama {new}")
    # Their brief says who to report to, by name.
    if any(n.startswith("w-") for n in tabs): raise SystemExit("Masih ada worker yang jalan dan mengenal nama lama. Tutup dulu, lalu ganti nama.")
    t = tabs.get(old)
    if t and t.get("status") in ("working", "blocked"): raise SystemExit(f"{core.CFG['name']} lagi kerja atau nunggu jawabanmu. Coba lagi setelah selesai.")
    if t:
        id = json.loads(core.sh([core.binary("hc"), "get", t["address"], "--json"]).stdout or "{}").get("labels", {}).get("herdr.tab")
        r = core.sh([core.binary("herdr-app"), "do", "tab.rename", json.dumps({"id": id, "name": new})]) if id else None
        if not r or r.returncode or '"error"' in r.stdout: raise SystemExit("Tab gagal diganti namanya; nama belum berubah")
    with core.edit_config() as cfg: cfg["coordinator"] = new
    core.CFG = core.load_config()
    name = core.CFG["name"]; core.tell_name()
    if t and t.get("status"):  # without an agent the tab is a plain shell
        try:
            core.to_coordinator("/rename " + new, t)
            core.to_coordinator(f"Mulai sekarang namamu {name}. Cukup balas ok.", t)
        except SystemExit as e: raise SystemExit(f"Nama sudah {name}, tapi sesinya belum tahu. Ketik /rename {new} di tab-nya. ({e})")
    print("Nama koordinator sekarang " + name)


def main():
    p = argparse.ArgumentParser(description=__doc__); s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("show"); s.add_parser("set").add_argument("name")
    a = p.parse_args()
    if a.cmd == "set": change(a.name)
    else: print(f"{core.CFG['name']} (tab {core.CFG['coordinator']})")


main()
