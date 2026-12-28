// Right panel: BOARD on Rani's tab (or anywhere without an item), WORKER on a worker's tab.
import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { exec, run, spaces, theme } from "herdr";
import { act, ago, agentOf, copy, dayKey, decisions, greeting, itemOf, live, liveCount, money, openItems, refreshForge, reload, stamp, store, tabOf, tilde, who } from "./data.js";
import { C, MONO, bar, btn, chip, heading, history, label, mono, next, phase, rich, slab, status, stop, icon } from "./ui.js";
import { open, openSession } from "./frame.js";

export const goto = item => { const t = tabOf(item); if (!t) return openSession(item.id); run("space.select", { id: spaces().find(s => s.tabs.some(x => x.id === t.id)).id }); run("tab.select", { id: t.id }); };

// Claude is the usual worker, so only another agent is named. Cost and context come from Claude Code's status line.
const other = item => (item.worker?.agent ?? "claude") !== "claude";
// "MATI" is only news for open work whose worker is gone: not for work that never started or is finished.
const session = (item, st) => Boolean(st) || (Boolean(item.worker) && !["done", "dropped"].includes(item.status));

export function card(item, on, wide = false) {
  const t = theme(), ask = item.status === "needs_decision", st = live(item);
  const color = ask ? C.lime : st === "done" ? C.green : st === "blocked" ? C.orange : C.purple;
  return slab(color, v_flex().w_full().p(9).gap(6)
    .child(h_flex().w_full().gap(6).items_center().child(mono(item.id, 11).font_bold().flex_1().min_w(0).truncate()).when(session(item, st), el => el.child(status(st))))
    .child(div().w_full().text_size(11.5).line_height("16px").child(item.title))
    .when(ask, el => el.child(div().w_full().px(6).py(4).bg(C.lime).text_color(C.ink).font_family(MONO).text_size(10).line_height("14px").font_bold().child(`? ${item.decision}`)))
    .when(!ask && Boolean(item.next), el => el.child(next(item.next, 10.5, t.muted).line_height("14px")))
    .child(h_flex().w_full().pt(6).border_t(1).border_color(t.border).gap(5).items_center().child(phase(item)).when(other(item), el => el.child(chip(item.worker.agent.toUpperCase(), C.cyan))).when(Boolean(item.ref), el => el.child(mono(item.ref, 9.5).text_color(t.muted)))
      .child(div().flex_1()).child(mono(item.usage ? `≈${money(item.usage.cost)}` : ago(item.updated), 10).text_color(C.pink))), { id: `card-${item.id}`, on, off: 3 }).w(wide ? "100%" : 215).flex_none();
}

export class PanelView {
  constructor() { this.tab = "ringkas"; this.board = false; }
  head(title, sub, right) {
    const t = theme();
    return h_flex().h(52).flex_none().px(12).gap(8).items_center().border_b(1.5).border_color(C.grey)
      .child(v_flex().flex_1().min_w(0).gap(2).child(div().text_size(12.5).font_bold().child(title)).child(mono(sub, 9.5).text_color(t.muted).truncate())).children(right)
      .child(h_flex().id("refresh").size(27).flex_none().items_center().justify_center().border(1.5).border_color(C.grey).bg(t.raised).cursor_pointer().hover(s => s.border_color(C.lime)).tooltip("Muat ulang")
        .on_click((_e, cx) => cx.spawn(async () => { await reload(); await refreshForge(); })).child(icon("refresh", 13)));
  }
  render() {
    const tab = spaces().find(s => s.active)?.tabs.find(x => x.active), item = tab && itemOf(tab.name);
    if (item?.id !== this.item) { this.item = item?.id; this.board = false; }
    return v_flex().size_full().min_h(0).bg(theme().chrome).children(item && !this.board ? this.worker(item, tab) : this.boardView(item));
  }
  boardView(item) {
    const t = theme(), s = store.snap, f = s.forge, today = s.stats[dayKey(new Date())] ?? {}, asks = decisions(), n = s.inbox.length;
    const mode = s.config.mode, max = s.config.max_workers, count = liveCount(), rani = (today.cost ?? 0) - openItems().reduce((a, i) => a + (i.usage?.today ?? 0), 0);
    const box = (color, name, big, rows, on) => slab(color, v_flex().p(9).gap(4).child(label(name)).child(div().text_size(18).font_bold().text_color(color).child(String(big))).children(rows), { off: 3, id: `box-${name}`, on }).flex_1().min_w(0);
    const line = (a, b, strong) => h_flex().w_full().justify_between().child(mono(a, 9.5).text_color(strong ? t.foreground : t.muted)).child(mono(b, 9.5).text_color(strong ? t.foreground : t.muted));
    const doing = openItems().filter(i => i.status === "working"), queued = openItems().filter(i => i.status === "queued");
    const cards = items => h_flex().w_full().flex_wrap().gap(8).items_start().children(items.map(i => card(i, () => goto(i))));
    const limits = Object.entries(s.limits ?? {}).filter(([, v]) => typeof v?.used_percentage === "number");
    const names = { five_hour: "5 jam", seven_day: "7 hari" };
    const izin = s.izin.filter(x => x.at.slice(0, 10) === dayKey(new Date())).length;
    return [this.head("BOARD", "SEMUA WORKER", item ? [btn("to-worker", "WORKER {chevron-right}", (_e, cx) => { this.board = false; cx.notify(); })] : []),
      v_flex().id("board").flex_1().min_h(0).p(12).overflow_y_scrollbar().mode("hover")
        .when(Boolean(store.error), el => el.child(div().w_full().mb(10).p(8).border(1.5).border_color(C.red).child(mono(store.error, 10).text_color(C.red))))
        .child(slab(C.orange, v_flex().p(12).gap(9)
          .child(rich(greeting(), 18, null).font_bold())
          .child(rich(asks.length ? `${asks.length} item perlu dijawab {pickaxe}` : n ? `${n} hal di inbox {eye}` : "Siap! Nunggu tugas dari Bos {bolt}", 11.5).font_bold().text_color(asks.length || n ? C.orange : C.lime))
          .child(mono("Board worker & tugas", 10).text_color(t.muted))
          .when(f.repos.length > 0, el => el.child(mono(`ISSUE ${f.repos.map(([r, c]) => `${r.toUpperCase()} ${c}`).join(" · ")}`, 9.5).text_color(t.muted)))
          .child(mono(`PR & ISSUE ${stamp(f.at)}${store.busy ? " · mengambil…" : ""}`, 9.5).text_color(t.muted))
          .child(h_flex().child(slab(C.white, h_flex().px(9).h(25).gap(7).items_center().text_color(n ? C.ink : t.foreground).child(icon("inbox", 12)).child(rich(`INBOX ${n} {chevron-right}`, 10.5).font_bold()), { off: 3, border: C.white, bg: n ? C.lime : t.raised, on: () => open("inbox"), id: "to-inbox" })))
          .child(h_flex().w_full().gap(9).items_stretch()
            .child(box(C.lime, "WORKER", `${count}/${max}`, [h_flex().w_full().gap(2).children(Array.from({ length: max }, (_, i) => div().flex_1().h(6).bg(i < count ? C.lime : "#ffffff14"))), mono(`${openItems().length} item buka`, 9.5)], () => open("kanban")))
            .child(box(C.pink, "BIAYA HARI INI", `≈${money(today.cost)}`, [line("item buka", money((today.cost ?? 0) - rani)), line("sesi lain", money(rani)), mono("setara harga API", 9.5).text_color(t.dim)], () => open("summary"))))
          .child(h_flex().w_full().gap(9).items_stretch()
            .child(box(C.cyan, "PR PERLU REVIEW", f.review ?? 0, [mono(`PR saya ${f.mine ?? 0}`, 9.5), rich("lihat PR {chevron-right}", 9.5)], () => open("prs")))
            .child(box(C.orange, "ISSUE", f.issues ?? 0, [mono(`${f.assigned ?? 0} di-assign`, 9.5), rich("lihat issue {chevron-right}", 9.5)], () => open("issues"))))
          .child(label("BENSIN · KUOTA CLAUDE"))
          .child(v_flex().w_full().p(8).gap(6).border(1.5).border_color(C.green).child(mono("CLAUDE", 10).font_bold().text_color(C.green))
            .children(limits.length ? limits.map(([k, v]) => h_flex().w_full().gap(8).items_center().child(mono(names[k] ?? k.replaceAll("_", " "), 9.5).w(48).flex_none().text_color(t.muted)).child(div().flex_1().child(bar(v.used_percentage / 100, v.used_percentage > 80 ? C.red : C.green)))
              .child(mono(`${Math.round(v.used_percentage)}%`, 9.5).w(30).text_right())) : [mono("Muncul setelah Claude menjawab sekali.", 9.5).text_color(t.muted)])), { off: 5, border: C.white, id: "hero" }))
        .child(h_flex().w_full().mt(10).px(9).py(7).gap(6).border(1.5).border_color(C.grey).child(mono(`IZIN ${openItems().filter(i => live(i) === "blocked").length}`, 10).font_bold()).child(mono(`HARI INI ${izin} (HOOK)`, 9.5).text_color(t.muted)))
        .child(v_flex().w_full().mt(8).px(9).py(8).gap(7).border(1.5).border_color(C.grey)
          .child(h_flex().w_full().gap(6).items_center().child(mono("MODE LAPTOP", 10).font_bold()).child(mono(`${mode.ram ? `RAM ${mode.ram} GB · ` : ""}MCP ${mode.mcp ? "nyala" : "mati"} · cek ${mode.poll} mnt`, 9.5).text_color(t.muted)))
          .child(h_flex().w_full().flex_wrap().gap(5).children([["auto", "OTOMATIS"], ["programmer-gaji-umr", "PROGRAMMER GAJI UMR"], ["orang-have", "ORANG HAVE"]].map(([id, name]) => btn(`mode-${id}`, name, (_e, cx) => cx.spawn(() => act("laptop", ["set", id], "Mode laptop diganti. Berlaku untuk sesi baru")), { solid: s.config.laptop === id ? C.lime : null, color: s.config.laptop === "auto" && mode.id === id ? C.lime : null, small: true })))))
        .child(h_flex().w_full().mt(8).px(9).py(8).gap(6).items_center().border(1.5).border_color(C.grey).child(mono("KOORDINATOR", 10).font_bold())
          .child(mono(who(), 10).flex_1().min_w(0).truncate().text_color(t.muted)).child(btn("rename", "GANTI NAMA", () => open("name", {}, { width: 420, height: 150 }), { small: true })))
        .when(asks.length > 0, el => el.child(heading("01", "PERLU DIJAWAB {pickaxe}", C.lime)).child(cards(asks)))
        .child(heading("02", "DIKERJAIN {wind}", C.purple, chip(doing.length, C.purple, true))).child(doing.length ? cards(doing) : mono(`Belum ada worker. Minta ${who()} jalankan satu.`, 10.5).text_color(t.muted))
        .when(queued.length > 0, el => el.child(heading("03", "ANTRE", C.cyan)).child(cards(queued)))];
  }
  worker(item, tab) {
    const t = theme(), w = item.worker, u = item.usage, g = item.git, st = agentOf(tab)?.status ?? null;
    const seg = (id, name) => h_flex().id(`seg-${id}`).h(25).px(9).items_center().bg(this.tab === id ? C.lime : t.raised).text_color(this.tab === id ? C.ink : t.foreground).cursor_pointer().on_click((_e, cx) => { this.tab = id; cx.notify(); }).child(mono(name, 10).font_bold());
    const box = (color, name, big, rows) => slab(color, v_flex().p(9).gap(5).child(label(name)).child(div().text_size(17).font_bold().text_color(color).truncate().child(big)).children(rows), { off: 3, id: `w-${name}` }).flex_1().min_w(0);
    const rows = item.history.map(h => ({ stamp: stamp(h.at), ev: h.ev, text: h.text }));
    const steps = Object.entries({ build: "BIKIN", ship: "RILIS" });
    const body = { ringkas: () => [
      slab(C.white, v_flex().p(11).gap(8).child(h_flex().w_full().items_center().child(div().flex_1().min_w(0).truncate().text_size(15).font_bold().child(item.id.toUpperCase())).when(session(item, st), el => el.child(status(st))))
        .child(div().text_size(11.5).text_color(t.muted).child(item.title))
        .child(h_flex().w_full().gap(3).children(steps.map(([k, n]) => h_flex().flex_1().h(18).items_center().justify_center().border(1).border_color(item.phase === k ? C.lime : C.grey).bg(item.phase === k ? C.lime : t.background).text_color(item.phase === k ? C.ink : t.muted).child(mono(n, 9.5).font_bold()))))
        .child(mono(`FASE ${item.phase === "ship" ? 2 : 1}/2`, 9.5).text_color(t.muted)), { border: C.white, id: "w-hero" }),
      item.status === "needs_decision" ? div().w_full().p(10).bg(C.lime).text_color(C.ink).child(mono("PERLU DIJAWAB", 9.5).font_bold()).child(div().text_size(12).child(item.decision)) : null,
      v_flex().w_full().p(10).gap(4).border(1.5).border_color(C.grey).border_l(4).bg(t.raised).child(mono("LANGKAH BERIKUTNYA", 9.5).font_bold().text_color(C.lime)).child(div().text_size(12).child(item.next || "Belum dicatat worker.")),
      h_flex().gap(7).child(btn("folder", "FOLDER", () => exec("open", [w.worktree]))).child(btn("path", "SALIN PATH", () => copy(w.worktree))).child(btn("sesi", "SESI {chevron-right}", () => openSession(item.id))),
      h_flex().w_full().gap(9).items_stretch().child(u ? box(C.pink, "BIAYA", `≈${money(u.cost)}`, [mono(`hari ini ${money(u.today)}`, 9.5)]) : box(C.pink, "BIAYA", "-", [mono(other(item) ? "tidak tersedia" : "belum tercatat", 9.5)]))
        .child(box(C.green, "KONTEKS", u?.ctx_pct != null ? `${Math.round(u.ctx_pct)}%` : "-", [bar((u?.ctx_pct ?? 0) / 100, C.green), mono(u ? `${Math.round((u.ctx_tokens ?? 0) / 1000)} rb / ${Math.round((u.ctx_size ?? 0) / 1000)} rb` : other(item) ? "tidak tersedia" : "belum tercatat", 9.5)])),
      h_flex().w_full().gap(9).items_stretch().child(box(C.orange, "GIT", !g ? "-" : g.dirty ? `${g.dirty} file berubah` : g.ahead == null ? "belum upstream" : g.ahead ? `${g.ahead} belum push` : "bersih", [mono(w.branch, 9.5).truncate()]))
        .child(box(C.cyan, "AKTIVITAS", ago(u?.at ?? item.updated, true), [mono(`laporan ${stamp(item.report_at)}`, 9.5)])),
      item.report ? slab(C.cyan, v_flex().p(10).gap(6).child(div().text_size(11.5).font_bold().child(`Laporan terakhir · ${stamp(item.report_at)}`)).child(div().text_size(11.5).line_height("17px").child(item.report)), { border: C.cyan, off: 0, id: "rep" }) : null,
      v_flex().w_full().p(10).gap(8).border(1.5).border_color(C.purple).child(div().text_size(11.5).font_bold().child("Progres terbaru")).child(history(rows.filter(h => h.ev === "progress").slice(0, 4).map(({ stamp, text }) => ({ stamp, text })))),
    ], detail: () => [heading("01", "INFO"), history([["REPO", tilde(item.repo)], ["TAB", `${w.name} · ${w.terminal}`], ["BRANCH", `${w.branch} · dari ${w.base}`], ["WORKTREE", tilde(w.worktree)], ["AGENT", w.agent ?? "claude"], ["SESI", w.session ?? "-"], ["MODEL", u?.model ?? "-"], ["DIBUAT", stamp(item.created)], ["UPDATE", stamp(item.updated)]].map(([stamp, text]) => ({ stamp, text }))),
      heading("02", "BRIEF WORKER"), div().w_full().p(10).border(1.5).border_color(C.grey).bg(t.raised).text_size(11.5).line_height("17px").child(item.brief || "-")],
    riwayat: () => [heading("01", `LAPORAN TERAKHIR · ${stamp(item.report_at)}`, C.cyan), div().w_full().p(10).border(1.5).border_color(C.grey).bg(t.raised).text_size(11.5).line_height("17px").child(item.report || "Belum ada laporan."),
      heading("02", "TIMELINE", C.purple, chip(rows.length, C.purple, true)), v_flex().w_full().gap(10).children(rows.map((h, i) => v_flex().w_full().pl(10).gap(4).border_l(2).border_color(i ? C.grey : C.lime).child(h_flex().gap(6).items_center().child(mono(h.stamp, 9.5).text_color(t.muted)).child(chip(h.ev.toUpperCase(), t.foreground))).child(div().w_full().text_size(11.5).line_height("16px").child(h.text))))] }[this.tab]();
    return [this.head("WORKER", item.id, [h_flex().border(1.5).border_color(C.grey).child(seg("ringkas", "RINGKAS")).child(seg("detail", "DETAIL")).child(seg("riwayat", "RIWAYAT")), btn("to-board", "BOARD {chevron-right}", (_e, cx) => { this.board = true; cx.notify(); })]),
      v_flex().id(`worker-${this.tab}`).flex_1().min_h(0).p(12).gap(10).overflow_y_scrollbar().mode("hover").children(body.filter(Boolean))];
  }
}
