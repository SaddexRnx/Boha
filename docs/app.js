"use strict";
const c = document.querySelector(".stage canvas"), g = c.getContext("2d");
const shapes = ["M0 -60C24.0 70.0 76.7 80.2 140.7 108.6A100 100 0 1 1 0 200ZM60 200a40 40 0 1 0 80 0a40 40 0 1 0 -80 0Z", "M0 200a100 100 0 1 1 200 0a100 100 0 1 1 -200 0ZM60 200a40 40 0 1 0 80 0a40 40 0 1 0 -80 0Z", "M0 -60C24.0 70.0 76.7 80.2 140.7 108.6A100 100 0 0 1 200 200V300H140V200a40 40 0 0 0 -80 0V300H0Z", "M200 300H100A100 100 0 1 1 200 200ZM60 200a40 40 0 1 0 80 0a40 40 0 1 0 -80 0Z"].map((d) => new Path2D(d));
let seed = 7;
const R = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const lines = Array.from({ length: 420 }, () => ({ f: (R() + R() + R() + R() - 2) / 2, a: 0.04 + 0.16 * R() ** 3, h: R(), m: R(), n: R(), e: R(), p: R(), v: 0.1 + R() * 0.16, dot: R() < 0.7, w: 0.6 + R() * 0.8 }));
const bez = (a, b, d, e, t) => { const u = 1 - t; return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * d + t * t * t * e; };
const quiet = matchMedia("(prefers-reduced-motion: reduce)");
let W = 0, H = 0, r = 1, back, front, moving = [], raf = 0, shown = true;

const layer = () => { const l = document.createElement("canvas"); l.width = c.width; l.height = c.height; const k = l.getContext("2d"); k.setTransform(r, 0, 0, r, 0, 0); return [l, k]; };

// The background and the logo never change, so they are painted once and only the moving requests are redrawn.
function setup() {
  W = c.clientWidth; H = c.clientHeight; r = Math.min(2, devicePixelRatio || 1);
  if (!W) return;
  c.width = Math.round(W * r); c.height = Math.round(H * r);
  const S = Math.min(W * (W < 640 ? 0.6 : 0.44) / 848, H * 0.72 / 360), X = (W - 848 * S) / 2, Y = H * 0.5 - 120 * S, cy = Y + 200 * S;
  let b, f; [back, b] = layer(); [front, f] = layer();
  b.fillStyle = "#080304"; b.fillRect(0, 0, W, H); b.globalCompositeOperation = "lighter";
  const glow = b.createRadialGradient(X + 100 * S, cy, 0, X + 100 * S, cy, W * 0.36);
  glow.addColorStop(0, "rgba(170,10,32,.42)"); glow.addColorStop(1, "rgba(0,0,0,0)"); b.fillStyle = glow; b.fillRect(0, 0, W, H);
  moving = [];
  for (const l of lines) {
    const x0 = -30, x1 = X + (30 + l.e * 130) * S, y0 = cy + l.f * H * 1.05, y1 = cy + l.f * 95 * S;
    const m1 = x0 + (x1 - x0) * (0.45 + l.m * 0.12), m2 = x0 + (x1 - x0) * (0.62 + l.n * 0.1);
    const col = l.h > 0.82 ? "255,236,228" : l.h > 0.35 ? "255,58,72" : "190,14,38";
    b.strokeStyle = `rgba(${col},${l.a})`; b.lineWidth = l.w; b.beginPath(); b.moveTo(x0, y0); b.bezierCurveTo(m1, y0, m2, y1, x1, y1); b.stroke();
    if (l.dot) moving.push({ x0, x1, y0, y1, m1, m2, p: l.p, v: l.v, ink: [0, 1, 2, 3, 4].map((j) => `rgba(${col},${0.12 + j * 0.2})`) });
  }
  const xe = X + 838 * S;
  for (const [w, a] of [[26, 0.05], [10, 0.12], [1.8, 1]]) {
    const k = f.createLinearGradient(xe, 0, W, 0);
    k.addColorStop(0, w < 5 ? `rgba(255,236,228,${a})` : `rgba(255,60,72,${a})`); k.addColorStop(1, `rgba(255,60,72,${a * 0.3})`);
    f.strokeStyle = k; f.lineWidth = w; f.beginPath(); f.moveTo(xe, cy); f.lineTo(W, cy); f.stroke();
  }
  shapes.forEach((p, i) => {
    f.save(); f.translate(X + 216 * S * i, Y); f.scale(S, S);
    const k = f.createLinearGradient(0, -60, 40, 300);
    for (const [at, ink] of i ? [[0, "#ffffff"], [1, "#cdbfbe"]] : [[0, "#ff5a68"], [0.45, "#ec1b34"], [1, "#a80720"]]) k.addColorStop(at, ink);
    f.shadowColor = i ? "rgba(0,0,0,.7)" : "rgba(255,30,54,.6)"; f.shadowBlur = 40 * S * r; f.fillStyle = k; f.fill(p, "evenodd"); f.restore();
  });
}
function draw(now) {
  if (!W) return;
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "source-over"; g.drawImage(back, 0, 0);
  g.setTransform(r, 0, 0, r, 0, 0); g.globalCompositeOperation = "lighter"; g.lineCap = "round";
  for (const l of moving) {
    const t = (l.p + now / 1000 * l.v) % 1;
    for (let j = 0; j < 5; j++) {
      const A = Math.max(0, t - 0.03 + j * 0.006), B = A + 0.006;
      g.strokeStyle = l.ink[j]; g.lineWidth = 0.8 + j * 0.3; g.beginPath();
      g.moveTo(bez(l.x0, l.m1, l.m2, l.x1, A), bez(l.y0, l.y0, l.y1, l.y1, A)); g.lineTo(bez(l.x0, l.m1, l.m2, l.x1, B), bez(l.y0, l.y0, l.y1, l.y1, B)); g.stroke();
    }
  }
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "source-over"; g.drawImage(front, 0, 0);
}
const loop = (now) => { draw(now); raf = requestAnimationFrame(loop); };
const start = () => { cancelAnimationFrame(raf); if (quiet.matches) draw(1200); else if (shown) raf = requestAnimationFrame(loop); };
new ResizeObserver(() => { setup(); draw(1200); start(); }).observe(c);
new IntersectionObserver(([e]) => { shown = e.isIntersecting; start(); }).observe(c);
quiet.addEventListener("change", start);

const button = document.getElementById("copy"), commands = document.getElementById("commands");
let timer;
button.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(commands.textContent); button.textContent = "Copied"; }
  catch { getSelection().selectAllChildren(commands); button.textContent = "Selected, now copy"; }
  clearTimeout(timer); timer = setTimeout(() => { button.textContent = "Copy commands"; }, 1800);
});
