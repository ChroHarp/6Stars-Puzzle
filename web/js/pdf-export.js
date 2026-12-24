/**
 * Client-side 300 DPI A4 PDF exporter supporting 1-up, 2-up, and 3-up layouts.
 * Zero external dependencies — embeds JPEG stream inside a spec-compliant PDF 1.4.
 */

const A4_W = 2480; // 210 mm @ 300 DPI
const A4_H = 3508; // 297 mm @ 300 DPI
const A4_PT_W = 595.28;
const A4_PT_H = 841.89;
const FONT_STACK = '"Noto Sans TC", "PingFang TC", "Microsoft JhengHei", "Heiti TC", sans-serif';

function roundRectPath(ctx, x, y, w, h, r) {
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

function drawContained(ctx, img, boxX, boxY, boxW, boxH) {
  const iw = img.naturalWidth || img.width;
  const ih = img.naturalHeight || img.height;
  if (!iw || !ih) return;
  const scale = Math.min(boxW / iw, boxH / ih);
  const dw = iw * scale;
  const dh = ih * scale;
  const dx = boxX + (boxW - dw) / 2;
  const dy = boxY + (boxH - dh) / 2;
  ctx.drawImage(img, dx, dy, dw, dh);
}

function drawGuillotineCutLine(ctx, y, labelText) {
  ctx.save();
  ctx.strokeStyle = "#8a8279";
  ctx.lineWidth = 3;
  ctx.setLineDash([18, 12]);
  ctx.beginPath();
  ctx.moveTo(0, y);
  ctx.lineTo(A4_W, y);
  ctx.stroke();
  ctx.restore();

  // Small crisp pill badges on left and right edges so teachers see exact cut points
  ctx.save();
  ctx.font = `600 22px ${FONT_STACK}`;
  const tw = ctx.measureText(labelText).width;
  const pw = tw + 26;
  const ph = 34;
  [120, A4_W - 120 - pw].forEach((px) => {
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = "#a89f94";
    ctx.lineWidth = 2;
    roundRectPath(ctx, px, y - ph / 2, pw, ph, ph / 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#5f5850";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(labelText, px + pw / 2, y + 1);
  });
  ctx.restore();
}

function drawLegendInline(ctx, cx, y, fontSize = 24) {
  ctx.save();
  ctx.font = `500 ${fontSize}px ${FONT_STACK}`;
  ctx.textBaseline = "middle";

  const segs = [
    { type: "solid", color: "#242428", text: "實線：剪外框" },
    { type: "dashed", color: "#6e6e76", text: "灰虛線：壓摺痕" },
    { type: "red", color: "#dc2626", text: "紅虛線：剪缺口" },
  ];
  const sampleW = 48;
  const gapAfterLine = 10;
  const gapBetween = 34;
  const totalW = segs.reduce((sum, s, idx) => {
    return sum + sampleW + gapAfterLine + ctx.measureText(s.text).width + (idx < segs.length - 1 ? gapBetween : 0);
  }, 0);

  let x = cx - totalW / 2;
  segs.forEach((s) => {
    ctx.save();
    ctx.strokeStyle = s.color;
    ctx.lineWidth = s.type === "red" ? 6 : 4;
    if (s.type !== "solid") ctx.setLineDash([10, 6]);
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + sampleW, y);
    ctx.stroke();
    ctx.restore();

    x += sampleW + gapAfterLine;
    ctx.fillStyle = s.type === "red" ? "#b91c1c" : "#4b453f";
    ctx.textAlign = "left";
    ctx.fillText(s.text, x, y + 1);
    x += ctx.measureText(s.text).width + gapBetween;
  });
  ctx.restore();
}

/**
 * Render a 300 DPI A4 canvas (2480 x 3508) with 1, 2, or 3 six-star puzzles per page.
 */
export function renderMultiUpA4Canvas(starSource, { nameZh = "動物", enName = "", perPage = 1 } = {}) {
  const canvas = document.createElement("canvas");
  canvas.width = A4_W;
  canvas.height = A4_H;
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, A4_W, A4_H);

  if (perPage === 2) {
    const slotH = A4_H / 2; // 1754 px
    for (let i = 0; i < 2; i++) {
      const topY = i * slotH;
      const padX = 76;
      const padTop = 58;
      const padBot = 58;

      // Subtle inner frame
      ctx.strokeStyle = "#dfd7cc";
      ctx.lineWidth = 3;
      roundRectPath(ctx, padX, topY + padTop, A4_W - padX * 2, slotH - padTop - padBot, 26);
      ctx.stroke();

      // Compact single-line header
      const headerY = topY + padTop + 56;
      ctx.fillStyle = "#2a2622";
      ctx.font = `700 50px ${FONT_STACK}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const titleText = `六角星拼圖 — ${nameZh}`;
      ctx.fillText(titleText, padX + 44, headerY);

      if (enName) {
        const tw = ctx.measureText(titleText).width;
        ctx.fillStyle = "#7a7066";
        ctx.font = `400 28px ${FONT_STACK}`;
        ctx.fillText(enName, padX + 64 + tw, headerY + 4);
      }

      // Badge on right
      ctx.font = `700 24px ${FONT_STACK}`;
      const badge = "C1(1) 唯一解・二分之一版";
      const bw = ctx.measureText(badge).width + 36;
      const bx = A4_W - padX - 44 - bw;
      ctx.fillStyle = "#f9ebe3";
      ctx.strokeStyle = "#c25c36";
      ctx.lineWidth = 2.5;
      roundRectPath(ctx, bx, headerY - 22, bw, 44, 22);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#9f4625";
      ctx.textAlign = "center";
      ctx.fillText(badge, bx + bw / 2, headerY + 1);

      // Big centered six-star image
      drawContained(ctx, starSource, padX + 100, topY + padTop + 104, A4_W - (padX + 100) * 2, slotH - padTop - padBot - 224);

      // Compact single-line legend + student line
      const footBoxTop = topY + slotH - padBot - 108;
      ctx.fillStyle = "#faf7f2";
      ctx.strokeStyle = "#e2d8cb";
      ctx.lineWidth = 2;
      roundRectPath(ctx, padX + 36, footBoxTop, A4_W - (padX + 36) * 2, 82, 16);
      ctx.fill();
      ctx.stroke();

      drawLegendInline(ctx, padX + 510, footBoxTop + 41, 23);

      ctx.fillStyle = "#5a544e";
      ctx.font = `500 24px ${FONT_STACK}`;
      ctx.textAlign = "right";
      ctx.textBaseline = "middle";
      ctx.fillText("班級：_______  座號：____  姓名：___________", A4_W - padX - 70, footBoxTop + 42);
    }

    drawGuillotineCutLine(ctx, A4_H / 2, "✂ 沿此虛線對半裁切");
    return canvas;
  }

  if (perPage === 3) {
    const slotH = A4_H / 3; // ~1169.33 px
    for (let i = 0; i < 3; i++) {
      const topY = i * slotH;
      const padX = 72;
      const padY = 46;
      const innerH = slotH - padY * 2;
      const innerW = A4_W - padX * 2;

      // Subtle strip border
      ctx.strokeStyle = "#dfd7cc";
      ctx.lineWidth = 3;
      roundRectPath(ctx, padX, topY + padY, innerW, innerH, 24);
      ctx.stroke();

      // Left compact info panel
      const panelX = padX + 36;
      const panelY = topY + padY + 36;
      const panelW = 790;
      const panelH = innerH - 72;
      ctx.fillStyle = "#faf7f2";
      ctx.strokeStyle = "#e6ddd1";
      ctx.lineWidth = 2;
      roundRectPath(ctx, panelX, panelY, panelW, panelH, 20);
      ctx.fill();
      ctx.stroke();

      // Top accent strip inside info panel
      ctx.fillStyle = "#c25c36";
      roundRectPath(ctx, panelX + 36, panelY + 32, 160, 9, 4.5);
      ctx.fill();

      // Badge
      ctx.font = `700 24px ${FONT_STACK}`;
      const badge = "C1(1) 唯一解・三等分精簡版";
      const bw = ctx.measureText(badge).width + 34;
      ctx.fillStyle = "#f9ebe3";
      ctx.strokeStyle = "#c25c36";
      ctx.lineWidth = 2;
      roundRectPath(ctx, panelX + 36, panelY + 62, bw, 44, 22);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#9f4625";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(badge, panelX + 53, panelY + 85);

      // Compact title
      ctx.fillStyle = "#2a2622";
      ctx.font = `700 44px ${FONT_STACK}`;
      ctx.fillText("六角星立體拼圖", panelX + 36, panelY + 170);

      ctx.fillStyle = "#c25c36";
      ctx.font = `800 66px ${FONT_STACK}`;
      ctx.fillText(nameZh, panelX + 36, panelY + 252);

      if (enName) {
        ctx.fillStyle = "#7a7066";
        ctx.font = `400 28px ${FONT_STACK}`;
        ctx.fillText(enName, panelX + 38, panelY + 314);
      }

      // Divider
      ctx.strokeStyle = "#e0d8cc";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(panelX + 36, panelY + 366);
      ctx.lineTo(panelX + panelW - 36, panelY + 366);
      ctx.stroke();

      // Ultra-compact legend
      const legendItems = [
        { type: "solid", color: "#242428", text: "實線：沿外框剪下" },
        { type: "dashed", color: "#6e6e76", text: "灰虛線：正反壓出摺痕" },
        { type: "red", color: "#dc2626", text: "紅虛線：剪開一道缺口" },
      ];
      legendItems.forEach((item, idx) => {
        const ly = panelY + 422 + idx * 54;
        ctx.save();
        ctx.strokeStyle = item.color;
        ctx.lineWidth = item.type === "red" ? 6 : 4;
        if (item.type !== "solid") ctx.setLineDash([12, 7]);
        ctx.beginPath();
        ctx.moveTo(panelX + 40, ly);
        ctx.lineTo(panelX + 116, ly);
        ctx.stroke();
        ctx.restore();

        ctx.fillStyle = item.type === "red" ? "#b91c1c" : "#48423c";
        ctx.font = `600 28px ${FONT_STACK}`;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(item.text, panelX + 136, ly + 1);
      });

      // Tiny fold hint
      ctx.fillStyle = "#6c6258";
      ctx.font = `400 23px ${FONT_STACK}`;
      ctx.fillText("挑戰：找出正確頭、身、尾，摺成正四面體！", panelX + 38, panelY + 608);

      // Student info lines
      ctx.fillStyle = "#48423c";
      ctx.font = `500 26px ${FONT_STACK}`;
      ctx.fillText("班級：__________   座號：______", panelX + 38, panelY + 694);
      ctx.fillText("姓名：__________________", panelX + 38, panelY + 754);

      // Right large six-star area (fills almost full strip height!)
      const starBoxX = panelX + panelW + 30;
      const starBoxW = padX + innerW - 24 - starBoxX;
      drawContained(ctx, starSource, starBoxX, topY + padY + 18, starBoxW, innerH - 36);
    }

    drawGuillotineCutLine(ctx, A4_H / 3, "✂ 沿此虛線三等分裁切");
    drawGuillotineCutLine(ctx, (A4_H * 2) / 3, "✂ 沿此虛線三等分裁切");
    return canvas;
  }

  // Fallback 1-up A4 layout (used by browser customizer)
  const margin = 90;
  ctx.strokeStyle = "#d6cec2";
  ctx.lineWidth = 5;
  roundRectPath(ctx, margin, margin, A4_W - margin * 2, A4_H - margin * 2, 36);
  ctx.stroke();

  ctx.fillStyle = "#c25c36";
  roundRectPath(ctx, margin + 36, margin + 36, A4_W - (margin + 36) * 2, 16, 8);
  ctx.fill();

  ctx.font = `700 34px ${FONT_STACK}`;
  const badge = "C1(1) 唯一解經典版";
  const bw = ctx.measureText(badge).width + 56;
  ctx.fillStyle = "#f7ede2";
  ctx.strokeStyle = "#c25c36";
  ctx.lineWidth = 3;
  roundRectPath(ctx, A4_W / 2 - bw / 2, 195, bw, 62, 31);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#a04423";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(badge, A4_W / 2, 227);

  ctx.fillStyle = "#2a2622";
  ctx.font = `700 92px ${FONT_STACK}`;
  ctx.fillText(`六角星立體動物拼圖 — ${nameZh}`, A4_W / 2, 340);

  if (enName) {
    ctx.fillStyle = "#786e62";
    ctx.font = `400 42px ${FONT_STACK}`;
    ctx.fillText(enName, A4_W / 2, 422);
  }

  ctx.fillStyle = "#48423c";
  ctx.font = `400 36px ${FONT_STACK}`;
  ctx.fillText("挑戰：剪下外框與紅色缺口，將六角星摺成正四面體，拼出一隻完整的立體動物！", A4_W / 2, 498);

  drawContained(ctx, starSource, 150, 580, A4_W - 300, 1980);

  const boxTop = 2630;
  ctx.fillStyle = "#faf7f2";
  ctx.strokeStyle = "#d6cec2";
  ctx.lineWidth = 3;
  roundRectPath(ctx, 170, boxTop, A4_W - 340, 540, 28);
  ctx.fill();
  ctx.stroke();

  drawLegendInline(ctx, A4_W / 2, boxTop + 78, 34);

  ctx.strokeStyle = "#e0d8cc";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(230, boxTop + 140);
  ctx.lineTo(A4_W - 230, boxTop + 140);
  ctx.stroke();

  const steps = [
    ["① 剪下", "沿黑色實線剪下六角星，\n並剪開上方紅色缺口。"],
    ["② 壓摺痕", "沿內部灰色虛線來回\n正反壓出清楚摺痕。"],
    ["③ 找部位", "避開重複的干擾圖，\n找出正確頭、身、尾。"],
    ["④ 摺立體", "先摺成平行四邊形展開圖，\n再合攏成正四面體！"],
  ];
  const colW = (A4_W - 440) / 4;
  steps.forEach(([h, d], idx) => {
    const cx = 220 + colW * idx + colW / 2;
    ctx.textAlign = "center";
    ctx.fillStyle = "#c25c36";
    ctx.font = `700 38px ${FONT_STACK}`;
    ctx.fillText(h, cx, boxTop + 225);
    ctx.fillStyle = "#48423c";
    ctx.font = `400 32px ${FONT_STACK}`;
    d.split("\n").forEach((line, li) => ctx.fillText(line, cx, boxTop + 315 + li * 48));
  });

  ctx.fillStyle = "#5a544e";
  ctx.font = `400 33px ${FONT_STACK}`;
  ctx.textAlign = "center";
  ctx.fillText("班級：__________     座號：______     姓名：______________     完成日期：____ / ____", A4_W / 2, 3260);
  ctx.fillStyle = "#827a70";
  ctx.font = `400 28px ${FONT_STACK}`;
  ctx.fillText("理論改編自第 65 屆全國科展國小數學組第一名《尋找迷失的立體羊》（高雄市勝利國小）", A4_W / 2, 3348);

  return canvas;
}

/**
 * Convert an HTMLCanvasElement into a single-page A4 PDF 1.4 Blob using JPEG DCTDecode.
 */
export function canvasToA4PdfBlob(canvas, jpegQuality = 0.88) {
  const dataUrl = canvas.toDataURL("image/jpeg", jpegQuality);
  const b64 = dataUrl.split(",")[1];
  const binaryStr = atob(b64);
  const jpegBytes = new Uint8Array(binaryStr.length);
  for (let i = 0; i < binaryStr.length; i++) {
    jpegBytes[i] = binaryStr.charCodeAt(i);
  }

  const enc = new TextEncoder();
  const chunks = [];
  let offset = 0;
  const offsets = [0]; // object 0 unused

  const pushStr = (s) => {
    const b = enc.encode(s);
    chunks.push(b);
    offset += b.length;
  };
  const pushBytes = (b) => {
    chunks.push(b);
    offset += b.length;
  };

  pushStr("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");

  // 1: Catalog
  offsets.push(offset);
  pushStr("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n");

  // 2: Pages
  offsets.push(offset);
  pushStr("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n");

  // 3: Page (A4 portrait in pt)
  offsets.push(offset);
  pushStr(
    `3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${A4_PT_W} ${A4_PT_H}] ` +
    `/Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>\nendobj\n`
  );

  // 4: Image XObject
  offsets.push(offset);
  pushStr(
    `4 0 obj\n<< /Type /XObject /Subtype /Image /Width ${canvas.width} /Height ${canvas.height} ` +
    `/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpegBytes.length} >>\nstream\n`
  );
  pushBytes(jpegBytes);
  pushStr("\nendstream\nendobj\n");

  // 5: Content stream placing image full-bleed on A4
  const contentStream = `q ${A4_PT_W} 0 0 ${A4_PT_H} 0 0 cm /Im0 Do Q\n`;
  offsets.push(offset);
  pushStr(`5 0 obj\n<< /Length ${contentStream.length} >>\nstream\n${contentStream}endstream\nendobj\n`);

  // xref
  const xrefStart = offset;
  pushStr(`xref\n0 ${offsets.length}\n`);
  pushStr("0000000000 65535 f \n");
  for (let i = 1; i < offsets.length; i++) {
    pushStr(String(offsets[i]).padStart(10, "0") + " 00000 n \n");
  }
  pushStr(`trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xrefStart}\n%%EOF\n`);

  return new Blob(chunks, { type: "application/pdf" });
}

function loadImage(url) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`無法載入圖片：${url}`));
    img.src = url;
  });
}

function triggerDownload(url, filename) {
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

/**
 * Download an A4 PDF in 1-up, 2-up, or 3-up layout.
 * Uses pre-rendered a4PdfUrl directly for 1-up gallery puzzles for maximum crispness.
 */
export async function downloadMultiUpPdf({
  id = "puzzle",
  nameZh = "動物",
  enName = "",
  starUrl = "",
  starCanvas = null,
  a4PdfUrl = "",
  perPage = 1,
}) {
  const count = [1, 2, 3].includes(Number(perPage)) ? Number(perPage) : 1;
  const suffix = count === 1 ? "" : `-${count}up`;
  const filename = `six-star-${id}${suffix}.pdf`;

  if (count === 1 && a4PdfUrl) {
    triggerDownload(a4PdfUrl, filename);
    return filename;
  }

  const starSource = starCanvas || (await loadImage(starUrl));
  const a4Canvas = renderMultiUpA4Canvas(starSource, { nameZh, enName, perPage: count });
  const blob = canvasToA4PdfBlob(a4Canvas);
  const blobUrl = URL.createObjectURL(blob);
  triggerDownload(blobUrl, filename);
  setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
  return filename;
}
