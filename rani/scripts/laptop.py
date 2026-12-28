"""Mode laptop: seberapa banyak RAM yang boleh dipakai agent. `auto` memilih dari RAM komputer ini."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core


def main():
    p = argparse.ArgumentParser(description=__doc__); s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("status"); s.add_parser("set").add_argument("mode", choices=["auto", *core.MODES])
    a = p.parse_args()
    if a.cmd == "set":
        with core.edit_config() as cfg: cfg.update(laptop=a.mode, max_workers=None)
        core.CFG = core.load_config()
        # launchd keeps the interval it was started with
        if core.CFG["notify"]["enabled"] and sys.platform == "darwin":
            r = core.sh([sys.executable, "-I", os.path.join(core.ROOT, "scripts", "notify.py"), "enable"], timeout=60)
            if r.returncode: raise SystemExit("Mode tersimpan, tapi jadwal notifikasi gagal diperbarui: " + r.stderr.strip())
    m = core.CFG["mode"]
    print(f"Mode laptop: {m['title']} ({'dipilih dari RAM' if core.CFG['laptop'] == 'auto' else 'dipilih manual'}, RAM {m['ram']} GB) | maks {core.CFG['max_workers']} worker | server MCP {'nyala' if m['mcp'] else 'mati'} | cek data tiap {m['poll']} menit")
    if a.cmd == "set": print("Berlaku untuk sesi yang dibuka mulai sekarang.")


main()
