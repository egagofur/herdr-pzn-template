# Panduan untuk agent: pasang template Rani

Kamu memasang template ini di komputer penggunamu. Kerjakan berurutan. Pakai bahasa pengguna.

## Batasan
- Jangan meminta, membaca, menampilkan, atau menyimpan token, password, cookie, atau isi `.env`. Login (`gh auth login`, `glab auth login`, `mattermost login`) dikerjakan pengguna sendiri.
- Jangan pakai `sudo`. Jangan menjawab dialog "Trust this folder?" untuk pengguna.
- Memasang aplikasi yang kurang (Herdr, Claude Code, dan lain-lain) perlu persetujuan pengguna, dan hanya dari sumber resminya.
- Jangan mengubah file di luar yang dikerjakan `install.py`.

## 1. Cek kebutuhan
```bash
python3 install.py --check
```
Yang bertanda `KURANG` harus beres dulu. Herdr: https://github.com/herdrdev/herdr. Kalau `hc` atau folder `mods` belum ada, minta pengguna membuka aplikasi Herdr sekali sampai penyiapannya selesai.

## 2. Tanya pengguna (sekali saja, gabungkan)
1. Folder tempat repo-repo mereka (`--repo-root`, boleh lebih dari satu).
2. GitHub, GitLab, keduanya, atau tidak? (`--github`, `--gitlab-host <host>`). Cek `gh auth status` / `glab auth status`; kalau belum login, minta pengguna login.
3. Catat biaya dan limit Claude di board? (`--statusline`). Jelaskan: ini mengubah `statusLine` di `~/.claude/settings.json`; status line lama tetap tampil dan ada backup.
4. Pakai Mattermost atau Slack? Kalau tidak, lewati langkah 5.
5. Mau notifikasi walau jendela Herdr tertutup? Kalau tidak, lewati langkah 6.

Jangan tanya batas worker atau mode laptop: keduanya dipilih dari RAM. Sebutkan mode yang terpilih di akhir, dan cara menggantinya (`--laptop orang-have` atau `programmer-gaji-umr`).

## 3. Pasang
Tunjukkan dulu apa yang akan berubah, lalu pasang dengan opsi yang sama tanpa `--dry-run`:
```bash
python3 install.py --repo-root ~/code --github --dry-run
```
Folder Rani bawaannya `~/rani` (`--rani-home` untuk folder lain). File lama yang berbeda dibackup ke `~/.config/herdr-app/backups/`.

## 4. Aktifkan dan cek
```bash
herdr-app check ~/.config/herdr-app/mods/rani
herdr-app do layout.switch '{"name":"rani"}'
herdr-app status
python3 -I ~/rani/scripts/forge.py refresh
python3 -I ~/rani/scripts/start.py
```
Setelah itu jalankan `python3 install.py --doctor` dan bereskan yang bertanda `PERLU`.

`errors` di `status` harus kosong. Kalau font belum berubah: `herdr-app do app.restart`. Lewati `forge.py` kalau GitHub dan GitLab tidak dipakai. `herdr-app` atau `hc` tidak ada di PATH? Coba `~/.local/bin/`.

Lalu minta pengguna membuka tab **rani** dan menjawab dialog trust sendiri.

## 5. Adapter (opsional)
**Mattermost.** Butuh CLI [mattermost-agent](https://github.com/egagofur/Mattermost-Agent) terpasang dan pengguna sudah `mattermost login`.
```bash
python3 -I ~/rani/scripts/adapter.py check mattermost
python3 -I ~/rani/scripts/adapter.py enable mattermost --set url=https://chat.contoh.com
python3 -I ~/rani/scripts/adapter.py refresh mattermost
```
Melepasnya: `adapter.py disable mattermost`.

**Slack.** Ikuti `~/rani/adapters/slack/GUIDE.md`. Pengguna sendiri yang membuat app Slack dan menyimpan tokennya, di terminalnya sendiri. Jangan meminta tokennya dan jangan menjalankan `token_command`. Sesudah itu:
```bash
python3 -I ~/rani/scripts/adapter.py check slack
python3 -I ~/rani/scripts/adapter.py enable slack
```

## 6. Notifikasi (opsional, macOS)
```bash
python3 -I ~/rani/scripts/notify.py test
python3 -I ~/rani/scripts/notify.py enable
python3 -I ~/rani/scripts/notify.py status
```
Tanya dulu apakah notifikasi `test` benar-benar muncul di layar. Kalau tidak, minta pengguna mengizinkan Script Editor di System Settings > Notifications.

## 7. Tutup
Laporkan yang terpasang, yang dilewati, dan yang gagal. Beri contoh pertama untuk tab rani: `jalankan worker untuk project <nama repo>`. Kalau pengguna ingin melihat tampilannya dulu, tawarkan `python3 -I ~/rani/scripts/demo.py on`, dan `off` untuk menghapus contohnya.

## Perbarui dan lepas
- Perbarui: `git pull --ff-only`, lalu `python3 install.py`. Config dan data tetap. Jalankan juga setelah Herdr diperbarui.
- Lepas: `python3 install.py --uninstall`. Folder Rani berisi config dan data tetap ada; hapus hanya kalau pengguna minta.

## Mengubah repo ini
- Tes: `python3 -m unittest discover -s tests`. Mod: `herdr-app check herdr/mods/rani` (butuh `local.js` buatan installer, jadi cek hasil pasangnya).
- Jangan commit `config.json`, `data/`, atau alamat dan nama milik pribadi.
- Adapter baru: lihat bagian Adapter di README.
