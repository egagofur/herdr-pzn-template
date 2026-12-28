"""Isi contoh untuk Inbox dan Kanban, supaya tampilannya bisa dilihat sebelum ada kerjaan. `off` menghapusnya lagi."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

INBOX = [
    ("decision", "today", "Tanggal rilis fitur kupon?", "Pilih tanggalnya supaya tim bisa siap-siap.", ["a: Kamis, sesudah uji coba", "b: Senin depan"]),
    ("review", "normal", "Teks halaman bantuan sudah siap dibaca", "##### **Halaman bantuan versi 2**\n\nBaca sebentar, lalu setujui atau beri catatan.\n\n| Bagian | Status |\n|---|---|\n| Pembayaran | **Selesai** |\n| Pengiriman | Perlu dicek |\n\n[Lihat drafnya](https://example.com)", []),
    ("todo", "normal", "Perpanjang domain toko-online", "Jatuh tempo bulan depan.", []),
]
ITEMS = [
    ("queued", "build", "Rapikan pesan error saat checkout", "menunggu worker kosong", "", ""),
    ("working", "build", "Tambah pencarian produk", "tes 14 dari 18 lolos, lanjut kasus kosong", "", ""),
    ("needs_decision", "build", "Kirim ulang email struk", "nunggu Bos", "Kirim ulang otomatis 3 kali, atau cukup tombol manual? Saranku: otomatis 3 kali.", ""),
    ("done", "ship", "Perbaiki total harga di keranjang", "", "", "Diskon sekarang dihitung sebelum ongkir. 6 tes baru, semua lolos."),
]


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("cmd", choices=["on", "off"]); on = p.parse_args().cmd == "on"
    t = core.now()
    for name, empty in (("inbox.json", {"next": 1, "items": {}}), ("tracker.json", {"items": {}})):
        with core.edit(name, empty) as store:
            # Only rows made here carry this id prefix; everything else is left alone.
            for id in [i for i in store["items"] if i.startswith("demo-")]: del store["items"][id]
            if not on: continue
            if name == "inbox.json":
                for n, (type, urgency, title, ask, options) in enumerate(INBOX, 1):
                    store["items"][f"demo-{n}"] = {"id": f"demo-{n}", "title": "Contoh: " + title, "type": type, "urgency": urgency, "from": "Contoh", "source": "Contoh", "ask": ask, "context": "",
                                                   "options": options, "links": [], "related": "", "status": "open", "now": "", "now_at": None, "sent_at": None, "created": t, "updated": t, "history": [{"at": t, "ev": "added", "text": "contoh"}]}
            else:
                for n, (status, phase, title, next, decision, report) in enumerate(ITEMS, 1):
                    it = store["items"][f"demo-{n}"] = {"id": f"demo-{n}", "title": "Contoh: " + title, "repo": "toko-online", "status": status, "phase": phase, "next": next, "decision": decision, "report": report,
                                                        "created": t, "updated": t, "history": [{"at": t, "ev": "added", "text": "contoh"}]}
                    if status == "done": it.update(closed_at=t, report_at=t)
    print("Contoh dipasang. Hapus lagi: demo.py off" if on else "Contoh dihapus")


main()
