# Herdr PZN Template

[English](README.en.md)

![Mockup template: Explorer, chat dengan Rani, dan Board, dengan data contoh](docs/mockup.png)

Satu agent koordinator bernama **Rani**, banyak worker, dalam satu layar [Herdr](https://github.com/herdrdev/herdr). Terinspirasi dari video Programmer Zaman Now, [Programmer Wajib Punya AI Agent Harness](https://www.youtube.com/watch?v=4SwP4-2CL54). Ini buatan komunitas, bukan proyek resmi PZN atau Herdr.

Kamu bicara dengan Rani. Rani memilih repo, menjalankan worker, memantau, dan bertanya kalau butuh keputusanmu.

## Pasang lewat agent

Tempel ini ke Claude Code atau agent lain yang bisa menjalankan terminal:

```text
Pasang template Herdr dari https://github.com/egagofur/herdr-pzn-template.
Clone ke ~/herdr-pzn-template, baca AGENTS.md di dalamnya, lalu ikuti langkahnya.
Tanya aku dulu soal pilihan yang disebut di sana, dan tunjukkan hasil --dry-run sebelum memasang.
Jangan meminta token atau password; kalau perlu login, aku yang kerjakan.
```

## Pasang sendiri

Butuh [Herdr](https://github.com/herdrdev/herdr), [Claude Code](https://claude.com/claude-code), Git, dan Python 3.9+. `gh` dan `glab` opsional.

```bash
git clone https://github.com/egagofur/herdr-pzn-template ~/herdr-pzn-template
cd ~/herdr-pzn-template
python3 install.py --check
python3 install.py --repo-root ~/code --github
herdr-app do layout.switch '{"name":"rani"}'
python3 -I ~/rani/scripts/start.py
```

Buka tab **rani**, jawab dialog trust, lalu ketik misalnya `jalankan worker untuk project toko-online`.

Belum ada kerjaan? Isi Inbox dan Kanban dengan contoh dulu, lalu hapus lagi:

```bash
python3 -I ~/rani/scripts/demo.py on
```

```bash
python3 -I ~/rani/scripts/demo.py off
```

## Kalau ada masalah

```bash
python3 install.py --doctor
```

Perintah ini memeriksa program, file yang terpasang, config, pengaman, login, dan Herdr, lalu menulis saran untuk tiap masalah. Tidak ada yang diubah.

## Isinya

| Layar | Fungsi |
|---|---|
| Explorer | Semua space dan tab, dengan status tiap agent |
| Board / Worker | Ringkasan harian, yang perlu dijawab, detail satu worker |
| Inbox | Pertanyaan dan catatan. Pilih jawaban, terkirim ke Rani |
| PR, Issue | Dari GitHub dan GitLab, hanya dibaca |
| Kanban | Antre, dikerjain, perlu dijawab, selesai, plus riwayat sesi |
| Ringkasan | Biaya, item, izin, dan inbox per hari |

Layar PR menampilkan status CI, konflik, dan review dari GitHub dan GitLab. Filter PERLU DIPERBAIKI berisi PR-mu yang CI-nya gagal, konflik, atau diminta berubah. Tombol MINTA RANI PERBAIKI mengirim pesan ke Rani beserta nama cek yang gagal; tombol ini tidak push apa pun. Tanda "?" berarti statusnya belum diketahui, bukan lulus.

Tiap worker adalah sesi agent sendiri di git worktree sendiri (`<repo>/.claude/worktrees/<item>`, branch `feature/<item>`).

Worktree yang sudah selesai bisa dibersihkan satu per satu: `python3 -I ~/rani/scripts/cleanup.py list` menampilkan ukuran dan alasannya, `cleanup.py remove <item>` menghapus satu. Rani menawarkannya setelah PR di-merge dan selalu bertanya dulu. Penghapusan ditolak kalau sesinya masih jalan, ada perubahan atau commit yang belum di-push, stash, atau file seperti `.env`. Branch lokal hanya ikut dihapus kalau terbukti sudah di-merge.

## Agent worker

Rani selalu Claude Code. Worker bawaannya juga Claude Code, tapi bisa agent lain per tugas: `jalankan worker droid untuk toko-online`, atau ganti `agent` di config.

| `--agent` | Lapor ke Rani | Aksi keluar | Biaya dan konteks di board |
|---|---|---|---|
| `claude` | Langsung | Konfirmasi di tab worker | Ada, dengan `--statusline` |
| `droid` (Factory) | Lewat tracker | Ditolak; Rani yang menjalankannya setelah kamu setuju | Tidak tersedia |
| `agy` (Antigravity CLI) | Lewat tracker | Izin bawaan agent: hampir semua perintah ditanya, dan `git push`, `gh`, dan sejenisnya selalu ditanya | Tidak tersedia |

Model worker dipilih per agent di config, atau per tugas dengan `worker.py start --model <id>`. Contoh supaya semua worker Droid memakai DeepSeek Flash:

```json
"agents": { "droid": { "model": "deepseek-v4.1-flash-1017" } }
```

Daftar model Droid ada di `droid exec --help`. Kosong berarti model bawaan agent itu.

Agent lain bisa ditambah di `agents` pada config, misalnya `"codex": {"argv": ["codex"]}`. Isian yang tersedia: `{tab}`, `{session}`, `{settings}`, `{worktree}`, `{item}`, `{model}`. Agent tambahan tidak punya pengaman dari template ini; yang berlaku hanya izin bawaannya.

Droid menampilkan dialog trust di tab worker untuk tiap worktree baru; jawab dulu supaya tugasnya mulai.

Memakai agent lain berarti kode project itu ikut terkirim ke penyedianya.

## Mode laptop

Yang rakus RAM biasanya bukan agent-nya, tapi server MCP yang ikut dinyalakan tiap sesi. Di satu Mac 8 GB dengan sekitar 10 server MCP, satu sesi Claude Code memakai sekitar 880 MB; tanpa MCP sekitar 90 MB. Karena itu ada dua mode, dipilih otomatis dari RAM:

| Mode | Untuk RAM | Worker | Server MCP | Cek PR, issue, pesan |
|---|---|---|---|---|
| **Programmer Gaji UMR** | di bawah 16 GB | 3 | Mati | tiap 15 menit |
| **Orang Have** | 16 GB ke atas | 5 (10 mulai 30 GB) | Nyala | tiap 5 menit |

Ganti lewat tombol MODE LAPTOP di Board, atau:

```bash
python3 -I ~/rani/scripts/laptop.py set programmer-gaji-umr
```

Pilihan lain: `orang-have` dan `auto`. Mode berlaku untuk sesi yang dibuka sesudahnya. MCP hanya dimatikan untuk Rani dan worker Claude dari template ini, bukan untuk Claude Code yang kamu buka sendiri. Kalau satu tugas butuh MCP, misalnya Figma, minta Rani menjalankan workernya dengan MCP (`worker.py start --mcp`).

## Ganti nama Rani

Klik **GANTI NAMA** di Board (tab Worker), atau:

```bash
python3 -I ~/rani/scripts/name.py set "Siti"
```

Tab, sesi yang sedang jalan, tombol, dan pesan ikut nama baru; percakapannya tetap. Tutup worker yang masih jalan dulu, karena mereka mengenal nama lama. Folder `rani` dan perintah `rani.*` tidak berubah.

## Pengaturan

`~/rani/config.json`:

| Kunci | Arti |
|---|---|
| `laptop` | [Mode laptop](#mode-laptop): `auto`, `programmer-gaji-umr`, atau `orang-have` |
| `max_workers` | Batas worker. Kosong (`null`) = ikut mode laptop |
| `agent`, `agents` | Agent worker bawaan dan perintah tiap agent |
| `repo_roots` | Folder tempat Rani mencari repo |
| `github`, `gitlab_hosts` | Sumber PR dan issue |
| `boss`, `coordinator`, `space` | Sebutan untukmu, nama koordinator (ganti lewat `name.py`), nama space |
| `local_mcp` | Server MCP yang hanya bekerja di komputer ini, jadi tidak ditahan pengaman |
| `notify` | Notifikasi; nyalakan lewat `notify.py` |
| `adapters` | Diatur lewat `adapter.py` |

Gaya dan aturan Rani ada di `~/rani/CLAUDE.md`.

## Adapter

Sumber pesan luar masuk ke Inbox lewat adapter. Semuanya mati secara bawaan.

```bash
python3 -I ~/rani/scripts/adapter.py list
python3 -I ~/rani/scripts/adapter.py enable mattermost --set url=https://chat.contoh.com
python3 -I ~/rani/scripts/adapter.py disable mattermost
```

**Mattermost** memasukkan mention dan DM yang belum kamu balas, dan menutup itemnya setelah kamu balas. Butuh CLI [mattermost-agent](https://github.com/egagofur/Mattermost-Agent) yang sudah login.

**Slack** memasukkan mention dan DM yang belum kamu balas, dan menutup itemnya setelah kamu balas di thread atau DM itu. Butuh app internal Slack buatanmu sendiri dengan scope baca; tokennya disimpan di Keychain atau secret-tool, bukan di config. Caranya di [GUIDE.md](rani/adapters/slack/GUIDE.md). Belum diuji dengan workspace sungguhan.

PR, issue, dan adapter diambil otomatis hanya saat jendela Herdr terlihat, supaya hemat RAM, kecuali [notifikasi](#notifikasi) dinyalakan. Begitu dibuka lagi, data yang lewat waktu diambil dalam sekitar satu menit.

Membuat adapter baru: tambah folder `rani/adapters/<nama>/` berisi

- `adapter.json`: `title`, `description`, `defaults` (wajib ada `enabled` dan `minutes`)
- `adapter.py`: `check(cfg, core)` dan `fetch(cfg, state, waiting, core)`. `fetch` mengembalikan daftar `{key, title, from, source, ask, url, at, answered}`. Opsional `validate(cfg)`: lempar `ValueError` untuk menolak pengaturan sebelum disimpan
- `GUIDE.md`: cara Rani membalas lewat aplikasi itu

## Notifikasi

Opsional dan mati secara bawaan. Memberi tahu kalau ada pesan baru dari adapter, worker yang butuh keputusan atau menunggu izin, dan PR yang menunggu review-mu, juga saat jendela Herdr tertutup.

```bash
python3 -I ~/rani/scripts/notify.py test
python3 -I ~/rani/scripts/notify.py enable --minutes 5 --quiet-hours 22:00-07:00
python3 -I ~/rani/scripts/notify.py status
python3 -I ~/rani/scripts/notify.py disable
```

- Satu kejadian, satu notifikasi. Isi pesan dan judul PR tidak ditampilkan.
- Di macOS ini LaunchAgent yang jalan sebentar lalu selesai. Kalau notifikasi tidak muncul, izinkan Script Editor di System Settings > Notifications.
- Jalankan `enable` lagi setelah mengubah `minutes` atau memindahkan `gh`, `glab`, atau CLI adapter.
- Linux: layanan latarnya belum didukung. Isi `notify.enabled` = true di `config.json`, lalu jalankan `notify.py run` berkala dari cron atau systemd timer sendiri.

## Keamanan

- Tidak ada token di repo, config, atau data. Login tetap disimpan `gh`, `glab`, dan CLI adapter masing-masing.
- Installer tidak butuh sudo, tidak mengunduh apa pun, dan membackup file yang ia timpa. `--dry-run` menunjukkan semuanya dulu.
- Board hanya membaca GitHub, GitLab, Mattermost, dan Slack. Token Slack diambil lewat `token_command` tiap kali jalan dan tidak disimpan.
- Aksi keluar oleh Rani dan worker ditahan [pengaman](#pengaman-aksi-keluar).
- Isi pesan, issue, dan PR yang kamu teruskan ke Rani ikut terkirim ke penyedia model AI-mu. Cek aturan kantormu.
- Semua data board tersimpan lokal di `~/rani/data/`.

### Pengaman aksi keluar

Tujuannya: agent bekerja sendiri, dan kamu hanya ditanya untuk hal yang sampai ke orang lain. Perintah lokal seperti tes, build, commit, atau mematikan server dev tidak ditahan pengaman ini. Perintah Claude yang tidak bisa dibaca pengaman hanya ditahan kalau di dalamnya ada kata aksi keluar seperti `push`, `deploy`, atau `curl`; sisanya dinilai izin bawaan Claude Code. Di auto mode, izin bawaan itu jarang bertanya.

Dialog "Trust this folder?" datang dari Claude Code, sekali per repo, dan worktree worker ikut repo induknya. Template ini sengaja tidak menjawabnya untukmu, karena isi repo yang dipercaya bisa menjalankan perintah di komputermu.

Sebelum Rani atau worker menjalankan perintah shell atau tool MCP, sebuah hook (`~/rani/scripts/guard.py`) memeriksanya. Aksi yang sampai ke luar komputermu memunculkan konfirmasi di tab-nya, juga saat Claude Code memakai auto mode:

- push, PR/MR, merge, komentar, issue, rilis, dan perubahan lain lewat `git`, `gh`, atau `glab`
- publish paket, push image, deploy, `ssh`, dan kirim file ke komputer lain
- kirim pesan, dan request yang membawa data ke server selain localhost
- tool MCP yang bukan tool baca, kecuali server di `local_mcp`

Dua pengecualian untuk worker: push biasa ke branch-nya sendiri dari worktree-nya sendiri, dan mengunggah gambar bukti dari worktree itu ke project GitLab-nya sendiri. Gambarnya baru terlihat orang lain setelah ditautkan di MR atau komentar, yang tetap ditanya, tapi isinya tidak diperiksa pengaman. Force push, hapus branch, dan push ke branch lain tetap ditahan. Kalau hook-nya gagal berjalan, aksinya ditolak.

**Batasnya.** Ini pagar untuk agent yang keliru, bukan sandbox. Yang tidak tertangkap: program yang menyembunyikan aksinya (misalnya skrip yang memanggil API sendiri), klik di browser, agent lain yang dijalankan dari dalam sesi, dan sesi Claude yang kamu buka sendiri di luar template. Migrasi database juga belum ditahan; Rani hanya diinstruksikan bertanya. Untuk branch penting, tetap pakai branch protection di GitHub atau GitLab.

## Perbarui atau lepas

```bash
git pull --ff-only && python3 install.py
```

```bash
python3 install.py --uninstall
```

`--uninstall` mengembalikan layout bawaan dan status line lama, dan mematikan notifikasi. Config dan data di `~/rani` dibiarkan.

## Lisensi

[MIT](LICENSE). Font, ikon, dan bagian dari Herdr punya lisensi sendiri: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
