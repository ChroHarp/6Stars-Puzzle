/**
 * Client-side Six-Star C1(1) hexagram rendering engine (ES module).
 * Exact mirror of tools/geometry.py so teachers can customize and export
 * printable A4 PNG worksheets right in the browser with zero setup.
 */

const SQRT3 = Math.sqrt(3);

export const C1_1_CELLS = [
  // Inner ring
  { id: "I1", label: "內①", role: "b", isSolution: true,  verts: ["O", "V0", "V1"] },
  { id: "I2", label: "內②", role: "b", isSolution: false, verts: ["V2", "O", "V1"] },
  { id: "I3", label: "內③", role: "b", isSolution: false, verts: ["V3", "V2", "O"] },
  { id: "I4", label: "內④", role: "t", isSolution: false, verts: ["V3", "O", "V4"] },
  { id: "I5", label: "內⑤", role: "b", isSolution: false, verts: ["V4", "V5", "O"] },
  { id: "I6", label: "內⑥", role: "h", isSolution: false, verts: ["V0", "O", "V5"] },
  // Outer ring
  { id: "O1", label: "外1",  role: "blank", isSolution: false, verts: ["V0", "V1", "T1"] },
  { id: "O2", label: "外2",  role: "t", isSolution: false, verts: ["T2", "V2", "V1"] },
  { id: "O3", label: "外3",  role: "h", isSolution: false, verts: ["V2", "T3", "V3"] },
  { id: "O4", label: "外4",  role: "t", isSolution: true,  verts: ["T4", "V4", "V3"] },
  { id: "O5", label: "外5",  role: "h", isSolution: true,  verts: ["T5", "V5", "V4"] },
  { id: "O6", label: "外6",  role: "b", isSolution: false, verts: ["T6", "V0", "V5"] },
];

const OUTER_KEYS = ["V0", "T1", "V1", "T2", "V2", "T3", "V3", "T4", "V4", "T5", "V5", "T6"];
const INNER_FOLD_SEGMENTS = [
  ["V0", "V1"], ["V1", "V2"], ["V2", "V3"], ["V3", "V4"], ["V4", "V5"], ["V5", "V0"],
  ["O", "V1"], ["O", "V2"], ["O", "V3"], ["O", "V4"], ["O", "V5"],
];

const ROLE_NAMES_ZH = { h: "頭部", b: "身體", t: "尾巴" };

export function hexagramVertices(side, cx, cy) {
  const h = (SQRT3 / 2) * side;
  const s = side;
  return {
    O:  [cx, cy],
    V0: [cx, cy - s],
    V1: [cx - h, cy - 0.5 * s],
    V2: [cx - h, cy + 0.5 * s],
    V3: [cx, cy + s],
    V4: [cx + h, cy + 0.5 * s],
    V5: [cx + h, cy - 0.5 * s],
    T1: [cx - h, cy - 1.5 * s],
    T2: [cx - 2 * h, cy],
    T3: [cx - h, cy + 1.5 * s],
    T4: [cx + h, cy + 1.5 * s],
    T5: [cx + 2 * h, cy],
    T6: [cx + h, cy - 1.5 * s],
  };
}

/**
 * Draw triangle srcTri from srcCanvas into dstTri on ctx via exact 2D affine transform.
 */
function drawTexturedTriangle(ctx, srcCanvas, srcTri, dstTri) {
  const [[x0, y0], [x1, y1], [x2, y2]] = dstTri;
  const [[u0, v0], [u1, v1], [u2, v2]] = srcTri;

  const det = u0 * (v1 - v2) + u1 * (v2 - v0) + u2 * (v0 - v1);
  if (Math.abs(det) < 1e-8) return;

  const a = (x0 * (v1 - v2) + x1 * (v2 - v0) + x2 * (v0 - v1)) / det;
  const b = (y0 * (v1 - v2) + y1 * (v2 - v0) + y2 * (v0 - v1)) / det;
  const c = (x0 * (u2 - u1) + x1 * (u0 - u2) + x2 * (u1 - u0)) / det;
  const d = (y0 * (u2 - u1) + y1 * (u0 - u2) + y2 * (u1 - u0)) / det;
  const e = (x0 * (u1 * v2 - u2 * v1) + x1 * (u2 * v0 - u0 * v2) + x2 * (u0 * v1 - u1 * v0)) / det;
  const f = (y0 * (u1 * v2 - u2 * v1) + y1 * (u2 * v0 - u0 * v2) + y2 * (u0 * v1 - u1 * v0)) / det;

  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.closePath();
  ctx.clip();
  ctx.transform(a, b, c, d, e, f);
  ctx.drawImage(srcCanvas, 0, 0);
  ctx.restore();
}

/**
 * Trim near-white margins from an HTMLImageElement into an offscreen canvas.
 */
function trimToSubject(img) {
  const tmp = document.createElement("canvas");
  tmp.width = img.naturalWidth || img.width;
  tmp.height = img.naturalHeight || img.height;
  const tctx = tmp.getContext("2d");
  tctx.fillStyle = "#ffffff";
  tctx.fillRect(0, 0, tmp.width, tmp.height);
  tctx.drawImage(img, 0, 0);

  const { data, width, height } = tctx.getImageData(0, 0, tmp.width, tmp.height);
  let minX = width, minY = height, maxX = 0, maxY = 0;
  let found = false;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const idx = (y * width + x) * 4;
      const r = data[idx], g = data[idx + 1], b = data[idx + 2];
      if (r < 240 || g < 240 || b < 240) {
        if (x < minX) minX = x;
        if (y < minY) minY = y;
        if (x > maxX) maxX = x;
        if (y > maxY) maxY = y;
        found = true;
      }
    }
  }
  if (!found) return tmp;

  const padX = Math.round((maxX - minX) * 0.02);
  const padY = Math.round((maxY - minY) * 0.02);
  const sx = Math.max(0, minX - padX);
  const sy = Math.max(0, minY - padY);
  const sw = Math.min(width - sx, maxX - minX + 1 + padX * 2);
  const sh = Math.min(height - sy, maxY - minY + 1 + padY * 2);

  const out = document.createElement("canvas");
  out.width = sw;
  out.height = sh;
  out.getContext("2d").drawImage(tmp, sx, sy, sw, sh, 0, 0, sw, sh);
  return out;
}

/**
 * Build { t, b, h } texture sources matching tools/geometry.py.
 */
export function buildPartSources(img, mode = "sideview", scaleAdjust = 1.0) {
  if (mode === "parts") {
    const src = document.createElement("canvas");
    src.width = img.naturalWidth || img.width;
    src.height = img.naturalHeight || img.height;
    const sctx = src.getContext("2d");
    sctx.fillStyle = "#ffffff";
    sctx.fillRect(0, 0, src.width, src.height);
    sctx.drawImage(img, 0, 0);

    const pw = src.width / 3;
    const ph = src.height;
    const parts = {};
    ["t", "b", "h"].forEach((role, i) => {
      const panel = document.createElement("canvas");
      panel.width = Math.round(pw);
      panel.height = ph;
      panel.getContext("2d").drawImage(src, i * pw, 0, pw, ph, 0, 0, panel.width, ph);

      const margin = Math.min(panel.width, ph) * 0.06;
      const side = Math.min(panel.width - 2 * margin, (ph - 2 * margin) / (SQRT3 / 2));
      const th = (SQRT3 / 2) * side;
      const cx = panel.width / 2;
      const topY = (ph - th) / 2;
      const botY = topY + th;
      parts[role] = { canvas: panel, tri: [[cx, topY], [cx - side / 2, botY], [cx + side / 2, botY]] };
    });
    return parts;
  }

  if (mode === "fan") {
    const fw = img.naturalWidth || img.width;
    const fh = img.naturalHeight || img.height;
    const src = document.createElement("canvas");
    src.width = fw;
    src.height = fh;
    const sctx = src.getContext("2d");
    sctx.fillStyle = "#ffffff";
    sctx.fillRect(0, 0, fw, fh);
    sctx.drawImage(img, 0, 0);

    const s = Math.min(fw / 2.2, fh / 1.05);
    const ox = fw / 2;
    const oy = fh * 0.08;
    const th = (SQRT3 / 2) * s;
    const o = [ox, oy];
    const p0 = [ox - s, oy];
    const p1 = [ox - 0.5 * s, oy + th];
    const p2 = [ox + 0.5 * s, oy + th];
    const p3 = [ox + s, oy];
    return {
      t: { canvas: src, tri: [o, p0, p1] },
      b: { canvas: src, tri: [o, p1, p2] },
      h: { canvas: src, tri: [o, p2, p3] },
    };
  }

  // Default: "sideview" — place continuous animal across unwrapped 3-triangle fan
  const subject = trimToSubject(img);
  const fw = 2400;
  const fh = 1200;
  const fan = document.createElement("canvas");
  fan.width = fw;
  fan.height = fh;
  const fctx = fan.getContext("2d");
  fctx.fillStyle = "#ffffff";
  fctx.fillRect(0, 0, fw, fh);

  const s = Math.min(fw / 2.2, fh / 1.05);
  const ox = fw / 2;
  const oy = fh * 0.08;
  const th = (SQRT3 / 2) * s;
  const o = [ox, oy];
  const p0 = [ox - s, oy];
  const p1 = [ox - 0.5 * s, oy + th];
  const p2 = [ox + 0.5 * s, oy + th];
  const p3 = [ox + s, oy];

  const maxW = s * 1.54 * scaleAdjust;
  const maxH = th * 0.92 * scaleAdjust;
  const fitRatio = Math.min(maxW / subject.width, maxH / subject.height);
  const drawW = subject.width * fitRatio;
  const drawH = subject.height * fitRatio;
  const dx = ox - drawW / 2;
  let dy = oy + th * 0.45 - drawH / 2;
  dy = Math.max(oy + th * 0.03, Math.min(oy + th * 0.97 - drawH, dy));
  fctx.drawImage(subject, dx, dy, drawW, drawH);

  return {
    t: { canvas: fan, tri: [o, p0, p1] },
    b: { canvas: fan, tri: [o, p1, p2] },
    h: { canvas: fan, tri: [o, p2, p3] },
  };
}

/**
 * Draw the C1(1) hexagram star onto a canvas context.
 */
export function renderStarToContext(ctx, parts, { cx, cy, side, showAnswerKey = false }) {
  const verts = hexagramVertices(side, cx, cy);

  // Fill white star interior
  ctx.save();
  ctx.beginPath();
  OUTER_KEYS.forEach((k, i) => {
    const [x, y] = verts[k];
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.closePath();
  ctx.fillStyle = "#ffffff";
  ctx.fill();
  ctx.restore();

  // Warp 11 textured cells
  for (const cell of C1_1_CELLS) {
    if (cell.role === "blank") continue;
    const part = parts[cell.role];
    const dst = cell.verts.map((k) => verts[k]);
    drawTexturedTriangle(ctx, part.canvas, part.tri, dst);
  }

  // Internal dashed fold lines
  ctx.save();
  ctx.strokeStyle = "rgba(110, 110, 118, 0.85)";
  ctx.lineWidth = Math.max(1.5, side * 0.0055);
  ctx.setLineDash([side * 0.026, side * 0.018]);
  for (const [a, b] of INNER_FOLD_SEGMENTS) {
    ctx.beginPath();
    ctx.moveTo(verts[a][0], verts[a][1]);
    ctx.lineTo(verts[b][0], verts[b][1]);
    ctx.stroke();
  }
  ctx.restore();

  // Solid outer cut lines
  ctx.save();
  ctx.beginPath();
  OUTER_KEYS.forEach((k, i) => {
    const [x, y] = verts[k];
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.closePath();
  ctx.strokeStyle = "#242428";
  ctx.lineWidth = Math.max(2, side * 0.009);
  ctx.lineJoin = "round";
  ctx.stroke();
  ctx.restore();

  // Teacher Answer Key overlay
  if (showAnswerKey) {
    const fills = { b: "rgba(234, 88, 12, 0.30)", h: "rgba(22, 163, 74, 0.30)", t: "rgba(37, 99, 235, 0.30)" };
    const borders = { b: "#c2410c", h: "#15803d", t: "#1d4ed8" };

    for (const cell of C1_1_CELLS) {
      if (!cell.isSolution) continue;
      const pts = cell.verts.map((k) => verts[k]);
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pts[0][0], pts[0][1]);
      ctx.lineTo(pts[1][0], pts[1][1]);
      ctx.lineTo(pts[2][0], pts[2][1]);
      ctx.closePath();
      ctx.fillStyle = fills[cell.role];
      ctx.fill();
      ctx.strokeStyle = borders[cell.role];
      ctx.lineWidth = Math.max(3, side * 0.014);
      ctx.stroke();
      ctx.restore();

      const pcx = (pts[0][0] + pts[1][0] + pts[2][0]) / 3;
      const pcy = (pts[0][1] + pts[1][1] + pts[2][1]) / 3;
      const bw = side * 0.24;
      const bh = side * 0.17;
      ctx.save();
      ctx.fillStyle = "rgba(255,255,255,0.94)";
      ctx.strokeStyle = borders[cell.role];
      ctx.lineWidth = Math.max(1.5, side * 0.006);
      roundRect(ctx, pcx - bw / 2, pcy - bh / 2, bw, bh, side * 0.025);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = borders[cell.role];
      ctx.font = `700 ${Math.round(side * 0.062)}px "Noto Sans TC", "Microsoft JhengHei", sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(cell.label, pcx, pcy - side * 0.036);
      ctx.fillText(ROLE_NAMES_ZH[cell.role], pcx, pcy + side * 0.038);
      ctx.restore();
    }
  }

  // Prominent red dashed slit (V0 -> O)
  const [sx, sy] = verts.V0;
  const [ex, ey] = verts.O;
  ctx.save();
  ctx.strokeStyle = "rgba(255,255,255,0.85)";
  ctx.lineWidth = Math.max(4, side * 0.022);
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.lineTo(ex, ey);
  ctx.stroke();

  ctx.strokeStyle = "#dc2626";
  ctx.lineWidth = Math.max(3, side * 0.013);
  ctx.setLineDash([side * 0.032, side * 0.018]);
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.lineTo(ex, ey);
  ctx.stroke();
  ctx.restore();

  // Slit pill badge
  const label = "剪開缺口 ▼";
  const fontSize = Math.max(12, Math.round(side * 0.062));
  ctx.save();
  ctx.font = `700 ${fontSize}px "Noto Sans TC", "Microsoft JhengHei", sans-serif`;
  const tw = ctx.measureText(label).width;
  const bw = tw + fontSize * 0.85;
  const bh = fontSize * 1.48;
  const bx = sx - bw / 2;
  const by = sy - side * 0.165 - bh / 2;
  ctx.fillStyle = "rgba(255,255,255,0.95)";
  ctx.strokeStyle = "#dc2626";
  ctx.lineWidth = Math.max(1.2, side * 0.005);
  roundRect(ctx, bx, by, bw, bh, bh / 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#dc2626";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(label, sx, by + bh / 2 + 1);
  ctx.restore();
}

/**
 * Render a full 300-DPI-style A4 printable PNG canvas (1654 x 2339 px ~ 200 DPI sharp).
 */
export function renderA4Canvas(parts, { titleZh = "自訂動物", subtitle = "教師自訂六角星拼圖" } = {}) {
  const W = 1654;
  const H = 2339;
  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, W, H);

  // Border & top accent bar
  ctx.strokeStyle = "#d6cec2";
  ctx.lineWidth = 4;
  roundRect(ctx, 56, 56, W - 112, H - 112, 24);
  ctx.stroke();

  ctx.fillStyle = "#c25c36";
  roundRect(ctx, 82, 82, W - 164, 12, 6);
  ctx.fill();

  // Badge
  ctx.font = '700 23px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  const badgeText = "C1(1) 唯一解經典版";
  const bw = ctx.measureText(badgeText).width + 44;
  ctx.fillStyle = "#f7ede2";
  ctx.strokeStyle = "#c25c36";
  ctx.lineWidth = 2;
  roundRect(ctx, W / 2 - bw / 2, 130, bw, 42, 21);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#a04423";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(badgeText, W / 2, 152);

  // Title
  ctx.fillStyle = "#2a2622";
  ctx.font = '700 62px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.fillText(`六角星立體動物拼圖 — ${titleZh}`, W / 2, 228);

  ctx.fillStyle = "#786e62";
  ctx.font = '400 28px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.fillText(subtitle, W / 2, 282);

  ctx.fillStyle = "#48423c";
  ctx.font = '400 25px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.fillText("挑戰：剪下外框與紅色缺口，將六角星摺成正四面體，拼出一隻完整的立體動物！", W / 2, 330);

  // Main star
  renderStarToContext(ctx, parts, { cx: W / 2, cy: 1050, side: 380, showAnswerKey: false });

  // Legend & steps box
  const top = 1745;
  ctx.fillStyle = "#faf7f2";
  ctx.strokeStyle = "#d6cec2";
  ctx.lineWidth = 2;
  roundRect(ctx, 110, top, W - 220, 385, 20);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#2a2622";
  ctx.font = '700 26px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.textAlign = "left";
  ctx.fillText("圖例：", 155, top + 56);

  ctx.strokeStyle = "#242428";
  ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(255, top + 56); ctx.lineTo(340, top + 56); ctx.stroke();
  ctx.font = '400 23px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.fillText("實線：剪下", 358, top + 56);

  ctx.save();
  ctx.strokeStyle = "#6e6e76";
  ctx.lineWidth = 4;
  ctx.setLineDash([10, 7]);
  ctx.beginPath(); ctx.moveTo(560, top + 56); ctx.lineTo(645, top + 56); ctx.stroke();
  ctx.restore();
  ctx.fillText("灰虛線：內／外摺線", 663, top + 56);

  ctx.save();
  ctx.strokeStyle = "#dc2626";
  ctx.lineWidth = 5;
  ctx.setLineDash([10, 6]);
  ctx.beginPath(); ctx.moveTo(965, top + 56); ctx.lineTo(1050, top + 56); ctx.stroke();
  ctx.restore();
  ctx.fillStyle = "#b91c1c";
  ctx.fillText("紅虛線：剪開一道缺口", 1068, top + 56);

  ctx.strokeStyle = "#e0d8cc";
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(150, top + 100); ctx.lineTo(W - 150, top + 100); ctx.stroke();

  const steps = [
    ["① 剪下", "沿黑色實線剪下六角星，\n剪開上方紅色缺口。"],
    ["② 壓摺痕", "沿內部灰色虛線\n正反壓出清楚摺痕。"],
    ["③ 找部位", "避開重複干擾圖，\n找出正確頭、身、尾。"],
    ["④ 摺立體", "先摺成平行四邊形展開圖，\n再合攏成正四面體！"],
  ];
  const colW = (W - 280) / 4;
  steps.forEach(([h, d], i) => {
    const x = 140 + colW * i + colW / 2;
    ctx.textAlign = "center";
    ctx.fillStyle = "#c25c36";
    ctx.font = '700 26px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
    ctx.fillText(h, x, top + 162);
    ctx.fillStyle = "#48423c";
    ctx.font = '400 22px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
    d.split("\n").forEach((line, li) => ctx.fillText(line, x, top + 225 + li * 36));
  });

  ctx.fillStyle = "#5a544e";
  ctx.font = '400 23px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.textAlign = "center";
  ctx.fillText("班級：___________   座號：_____   姓名：_____________   完成日期：___ / ___", W / 2, 2180);

  ctx.fillStyle = "#827a70";
  ctx.font = '400 19px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
  ctx.fillText("理論改編自中華民國第 65 屆全國科展國小數學組第一名《尋找迷失的立體羊》", W / 2, 2236);

  return canvas;
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}
