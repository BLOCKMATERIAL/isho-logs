// Линейный график с перекрестием: данные лежат в <script type="application/json"> внутри .chart
const NS = "http://www.w3.org/2000/svg";
const mk = (n, a, p, t) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; p && p.append(e); return e; };
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.round(s) % 60).padStart(2, "0")}`;
document.querySelectorAll(".chart").forEach((box) => {
  const d = JSON.parse(box.querySelector("script").textContent), W = 1100, H = 300, L = 46, R = 20, T = 14, B = 28;
  const x = (v) => L + v / d.xmax * (W - L - R), y = (v) => T + (1 - v / 100) * (H - T - B);
  const svg = mk("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": d.title }, box);
  for (let v = 0; v <= 100; v += 25) { mk("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "#2e261b" }, svg); mk("text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, svg, v + "%"); }
  for (let v = 0; v <= d.xmax; v += 60) mk("text", { x: x(v), y: H - 8, "text-anchor": "middle" }, svg, mmss(v));
  (d.marks || []).forEach((m) => { mk("line", { x1: x(m.x), x2: x(m.x), y1: T, y2: H - B, stroke: "#a3927a", "stroke-width": 1.5, "stroke-dasharray": "6 4" }, svg); mk("text", { x: x(m.x) + 6, y: T + (m.dy || 12), class: "lab" }, svg, m.text); });
  d.series.forEach((s) => {
    mk("path", { d: s.pts.map((p, i) => (i ? "L" : "M") + x(p[0]) + " " + y(p[1])).join(""), fill: "none", stroke: s.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
    const e = s.pts[s.pts.length - 1]; mk("circle", { cx: x(e[0]), cy: y(e[1]), r: 4, fill: s.color, stroke: "#100c08", "stroke-width": 2 }, svg);
  });
  const cross = mk("line", { y1: T, y2: H - B, stroke: "#f2e6c9", visibility: "hidden" }, svg), tip = document.createElement("div"); tip.className = "tip"; tip.hidden = true; box.append(tip);
  svg.addEventListener("pointermove", (ev) => {
    const r = svg.getBoundingClientRect(), t = Math.max(0, Math.min(d.xmax, ((ev.clientX - r.left) / r.width * W - L) / (W - L - R) * d.xmax));
    cross.setAttribute("x1", x(t)); cross.setAttribute("x2", x(t)); cross.setAttribute("visibility", "visible"); tip.hidden = false; tip.replaceChildren(mmss(t));
    d.series.forEach((s) => {
      const last = s.pts[s.pts.length - 1], p = s.pts.reduce((a, b) => Math.abs(b[0] - t) < Math.abs(a[0] - t) ? b : a), row = document.createElement("div"), k = document.createElement("i"), b = document.createElement("b");
      k.style.background = s.color; b.textContent = t > last[0] + 3 ? "бой окончен" : p[1].toFixed(1) + "%"; row.append(k, b, " " + s.name); tip.append(row);
    });
    const px = x(t) / W * r.width; tip.style.top = "10px"; tip.style.left = Math.max(0, px > r.width / 2 ? px - tip.offsetWidth - 12 : px + 12) + "px";
  });
  svg.addEventListener("pointerleave", () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); });
});
