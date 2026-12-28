import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { closeOverlay, theme } from "herdr";
import { act, ago, copy, decisions, greeting, live, liveCount, openItems, script, stamp, store, tabOf, tilde, who } from "./data.js";
import { C, Composer, btn, heading, history, mono, rich, slab, stat, chip } from "./ui.js";
import { empty, esc, openSession, sheet, shut } from "./frame.js";
import { card, goto } from "./panel.js";

export class KanbanView {
  render() {
    const t = theme(), open = openItems(), asks = decisions(), max = store.snap.config.max_workers;
    const cols = [["01", "ANTRE", C.cyan, open.filter(i => i.status === "queued"), "Belum ada yang mampir {eye}"], ["02", "DIKERJAIN", C.purple, open.filter(i => i.status === "working"), "Lagi sepi {wind}"],
      ["03", "PERLU DIJAWAB", C.lime, asks, "Aman, nggak ada {circle-check}"], ["04", "SELESAI", C.green, store.snap.items.filter(i => i.status === "done").slice(0, 20), "Nunggu giliran {trophy}"]];
    return sheet(C.orange, "KANBAN", asks.length ? `${asks.length} item perlu dijawab {pickaxe}` : `${greeting()} Semua terkendali`, `${open.length} item buka · snapshot ${stamp(store.snap.at)}`, [stat("WORKER", `${liveCount()}/${max}`, C.lime), stat("PUTUSAN", asks.length, C.lime, asks.length > 0)],
      h_flex().flex_1().min_h(0).w_full().p(12).gap(12).items_stretch().children(cols.map(([n, name, color, items, none]) => v_flex().flex_1().min_w(0).h_full().min_h(0).border(1.5).border_color(C.grey).bg(t.background).child(div().flex_none().w_full().h(4).bg(color))
        .child(h_flex().flex_none().h(34).px(9).gap(7).items_center().border_b(1.5).border_color(C.grey).child(mono(n, 10.5).font_bold().text_color(color)).child(div().flex_1().text_size(12).font_bold().child(name)).child(chip(items.length, color, items.length > 0)))
        .child(v_flex().id(`col-${n}`).flex_1().min_h(0).p(9).gap(9).overflow_y_scrollbar().mode("hover").children(items.map(i => card(i, () => openSession(i.id), true))).when(!items.length, el => el.child(rich(none, 10).text_color(t.muted)))))));
  }
}

const QUICK = [["lanjut", "{scale} LANJUT + KEPUTUSAN", null], ["ringkas", "{help} RINGKAS STATUSNYA", "ringkas status item ini: sudah sampai mana, apa yang ditunggu"], ["tutup", "{check} TUTUP (DONE)", "tutup item ini (done) kalau hasilnya sudah aman"], ["drop", "{x} DROP", "drop item ini; worktree dan branch jangan dihapus"]];

export class SessionView {
  constructor(p, cx) {
    this.id = p.item; this.load(cx);
    this.composer = new Composer(`Tulis ke ${who()} soal sesi ini… (Enter kirim, Shift+Enter baris baru)`, text => act("tracker", ["send", this.id, text], `Terkirim ke ${who()}`));
  }
  load(cx) { const id = this.id; this.info = null; if (id) cx.spawn(async cx => { try { const v = JSON.parse(await script("tracker", ["session", id])); if (id === this.id) this.info = v; } catch (e) { this.info = { error: String(e.message ?? e), talk: [] }; } cx.notify(); }); }
  render() {
    const t = theme(), it = store.snap.items.find(i => i.id === this.id), w = it?.worker, st = it && live(it), info = this.info;
    if (!it) return empty("Item tidak ada", this.id ?? "");
    const say = { working: "workernya lagi kerja {wind}", blocked: "workernya nunggu izin kamu di tab-nya {hand}", done: "workernya udah selesai, nunggu dilihat {eye}", idle: "workernya siaga" }[st] ?? "sesinya sudah tutup";
    const kv = (k, v, can) => h_flex().w_full().gap(10).items_center().child(mono(k, 9.5).w(84).flex_none().text_color(t.muted)).child(mono(v, 10.5).flex_1().min_w(0).truncate()).when(Boolean(can), el => el.child(btn(`c-${k}`, "{copy} SALIN", () => copy(can), { small: true })));
    const alive = openItems().filter(i => live(i));
    return slab(C.cyan, v_flex().size_full().min_h(0)
      .child(h_flex().flex_none().h(64).px(14).gap(14).items_center().border_b(1.5).border_color(C.white).child(v_flex().flex_none().child(div().text_size(17).line_height("20px").font_bold().child("SESI")).child(div().text_size(17).line_height("20px").font_bold().text_color(C.lime).child("WORKER")))
        .child(v_flex().flex_1().min_w(0).gap(4).child(rich(`${it.id}: ${say}`, 12).font_bold().text_color(C.cyan).truncate()).child(mono(st ? `Worker masih jalan di ${w?.terminal} · ke tab-nya, atau titip pesan ke ${who()}` : `Titip pesan ke ${who()} untuk melanjutkan`, 10).text_color(t.muted).truncate()))
        .when(Boolean(tabOf(it)), el => el.child(btn("goto", "KE TAB WORKER {external}", () => { shut(); if (store.open) { const o = store.open; store.open = null; closeOverlay(o.id); } goto(it); }, { solid: C.purple }))).child(esc()))
      .child(h_flex().flex_none().flex_wrap().px(14).py(8).gap(6).items_center().border_b(1.5).border_color(C.grey).child(mono(`HIDUP ${alive.length}`, 9.5).font_bold().text_color(C.purple)).children(alive.map(i => btn(`al-${i.id}`, `{worker} ${i.id}`, (_e, cx) => { this.id = i.id; this.load(cx); cx.notify(); }, { solid: i.id === this.id ? C.lime : null, color: C.purple, small: true }))))
      .child(v_flex().id(`se-${it.id}`).flex_1().min_h(0).px(18).pb(14).overflow_y_scrollbar().mode("hover")
        .child(heading("01", `LAPORAN TERAKHIR · ${stamp(it.report_at)}`)).child(div().w_full().p(10).border(1.5).border_color(C.grey).bg(t.raised).text_size(12).line_height("17px").child(it.report || "Belum ada laporan."))
        .child(heading("02", "SESI WORKER")).child(w ? v_flex().w_full().p(11).gap(7).border(1.5).border_color(C.grey).bg(t.raised).child(kv("AGENT", w.agent ?? "claude")).child(kv("SESSION", w.session ?? "belum diketahui", w.session))
          .child(kv("TRANSCRIPT", info?.transcript ? `${Math.round(info.transcript.size / 1024)} KB · aktivitas terakhir ${ago(info.transcript.mtime * 1000, true)}` : info ? "belum ada" : "…")).child(kv("TAB", `${w.name} · ${w.terminal} · ${st ?? "tutup"}`)).child(kv("BRANCH", `${w.branch} · dari ${w.base}`, w.branch))
          .child(kv("WORKTREE", `${tilde(w.worktree)}${info ? (info.worktree_exists ? " · masih ada" : " · sudah tidak ada") : ""}`)).child(kv("REPO", tilde(it.repo))) : mono("Belum pernah dijalankan.", 10))
        .child(heading("03", "PERCAKAPAN TERAKHIR DI SESI")).children(info?.talk.length ? info.talk.map(m => v_flex().w_full().mb(7).p(9).gap(4).border(1).border_color(m.who === "worker" ? C.cyan : C.grey).border_l(4).bg(t.raised).child(mono(`${m.who.toUpperCase()} · ${stamp(m.at)}`, 9.5).font_bold().text_color(m.who === "worker" ? C.cyan : t.muted)).child(div().w_full().text_size(11.5).line_height("16px").child(m.text))) : [mono(info ? info.error ?? "Belum ada percakapan." : "Membaca…", 10).text_color(t.muted)])
        .child(heading("04", `RIWAYAT (${it.history.length})`)).child(history(it.history.map(h => ({ stamp: stamp(h.at), ev: h.ev, text: h.text })))))
      .child(v_flex().flex_none().px(18).py(11).gap(8).border_t(1.5).border_color(C.white).child(h_flex().gap(7).child(mono(`KIRIM KE ${who().toUpperCase()} · ${it.id.toUpperCase()}`, 10).font_bold().text_color(C.lime)).child(mono("klik salah satu di bawah atau tulis sendiri", 10).text_color(t.muted)))
        .child(h_flex().gap(7).children(QUICK.map(([id, name, text]) => btn(`q-${id}`, name, (_e, cx) => { this.composer.input.set_value(text ?? "lanjut, keputusannya: "); this.composer.input.focus(); cx.notify(); }, { small: true })))).child(this.composer.render("session"))), { off: 5, border: C.white, bg: t.chrome, id: "session" }).size_full();
  }
}
