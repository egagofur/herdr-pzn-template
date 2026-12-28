// The big sheet every overlay sits in, and how they open.
import { div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { closeOverlay, openOverlay, props, theme } from "herdr";
import { store } from "./data.js";
import { C, btn, mono, slab } from "./ui.js";

export function open(view, extra = {}, small = null) {
  if (!small) {
    const same = store.open?.view === view;
    if (store.open) closeOverlay(store.open.id);
    store.open = null;
    if (same) return;
  }
  const { width, height } = store.size;
  const id = openOverlay({ mod: "rani", kind: "dialog", frame: "none", props: { view, ...extra },
    width: Math.round(small?.width ?? width - 60), height: Math.round(small?.height ?? height - 64) });
  if (!small) store.open = { view, id };
}
export const openSession = id => open("session", { item: id }, { width: Math.min(1100, store.size.width - 140), height: store.size.height - 110 });
export const shut = () => closeOverlay(props().overlay);
export const esc = () => btn("esc", "ESC ×", shut);

export function sheet(color, title, sub, detail, right, body) {
  const t = theme();
  return slab(color, v_flex().size_full().min_h(0)
    .child(h_flex().flex_none().h(66).px(14).gap(14).items_center().border_b(1.5).border_color(C.white)
      .child(div().flex_none().text_size(24).font_bold().child(title))
      .child(v_flex().flex_1().min_w(0).gap(4).child(mono(sub, 12).font_bold().text_color(color).truncate()).child(mono(detail, 10).text_color(t.muted).truncate()))
      .children([...right, esc()]))
    .child(body), { off: 5, border: C.white, bg: t.chrome, id: "sheet" }).size_full();
}
export const split = (width, left, right) => h_flex().flex_1().min_h(0).w_full().items_stretch()
  .child(v_flex().w(width).flex_none().h_full().min_h(0).border_r(1.5).border_color(C.white).child(left)).child(v_flex().flex_1().min_w(0).h_full().min_h(0).child(right));
export const empty = (title, text) => v_flex().size_full().items_center().justify_center().gap(8).child(div().text_size(16).font_bold().child(title)).child(mono(text, 10.5).text_color(theme().muted));
