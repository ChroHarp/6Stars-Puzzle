/**
 * In-browser live Six-Star customizer wired to hexagram-engine.js.
 */

import { buildPartSources, renderA4Canvas, renderStarToContext } from "./hexagram-engine.js";

const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("custom-file");
const nameInput = document.getElementById("custom-name");
const scaleInput = document.getElementById("custom-scale");
const scaleValue = document.getElementById("scale-value");
const ansToggle = document.getElementById("custom-show-answer");
const previewCanvas = document.getElementById("custom-canvas");
const statusEl = document.getElementById("custom-status");
const downloadBtn = document.getElementById("custom-download-a4");
const downloadStarBtn = document.getElementById("custom-download-star");
const downloadPdfBtn = document.getElementById("custom-download-pdf");

let loadedImage = null;
let lastParts = null;

function redraw() {
  const ctx = previewCanvas.getContext("2d");
  const W = previewCanvas.width;
  const H = previewCanvas.height;
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, W, H);

  if (!loadedImage) {
    ctx.fillStyle = "#8a7f74";
    ctx.font = '600 22px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("拖曳圖片至此，或點擊左側上傳動物插圖", W / 2, H / 2 - 14);
    ctx.font = '400 16px "Noto Sans TC", "Microsoft JhengHei", sans-serif';
    ctx.fillText("（純白／透明底・單一主體側面朝右）", W / 2, H / 2 + 20);
    downloadBtn.disabled = true;
    downloadStarBtn.disabled = true;
    downloadPdfBtn.disabled = true;
    return;
  }

  const scale = parseFloat(scaleInput.value);
  lastParts = buildPartSources(loadedImage, "sideview", scale);
  renderStarToContext(ctx, lastParts, {
    cx: W / 2,
    cy: H / 2 + 12,
    side: 235,
    showAnswerKey: ansToggle.checked,
  });

  downloadBtn.disabled = false;
  downloadStarBtn.disabled = false;
  downloadPdfBtn.disabled = false;
  statusEl.textContent = `已即時套用（縮放 ${Math.round(scale * 100)}%）— 可直接下載 A4 PDF、六角星 PNG 或 A4 學習單`;
}

function handleFile(file) {
  if (!file || !file.type.startsWith("image/")) {
    statusEl.textContent = "請選擇 PNG、JPG 或 WebP 圖片檔。";
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    const img = new Image();
    img.onload = () => {
      loadedImage = img;
      if (!nameInput.value.trim()) {
        nameInput.value = file.name.replace(/\.[^.]+$/, "");
      }
      redraw();
    };
    img.src = reader.result;
  };
  reader.readAsDataURL(file);
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    fileInput.click();
  }
});
fileInput.addEventListener("change", () => {
  if (fileInput.files?.[0]) handleFile(fileInput.files[0]);
});

["dragenter", "dragover"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("is-dragover");
  });
});
["dragleave", "drop"].forEach((evt) => {
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("is-dragover");
  });
});
dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer?.files?.[0];
  if (file) handleFile(file);
});

scaleInput.addEventListener("input", () => {
  scaleValue.textContent = `${Math.round(parseFloat(scaleInput.value) * 100)}%`;
  redraw();
});
ansToggle.addEventListener("change", redraw);

downloadBtn.addEventListener("click", () => {
  if (!lastParts) return;
  const titleZh = nameInput.value.trim() || "自訂動物";
  const a4 = renderA4Canvas(lastParts, { titleZh, subtitle: "線上自訂模板（由瀏覽器即時產生）" });
  const a = document.createElement("a");
  a.href = a4.toDataURL("image/png");
  a.download = `six-star-${titleZh}-a4.png`;
  a.click();
});

downloadPdfBtn.addEventListener("click", () => {
  if (!lastParts || typeof window.openPdfLayoutDialog !== "function") return;
  const starCanvas = document.createElement("canvas");
  starCanvas.width = 1600;
  starCanvas.height = 1450;
  const ctx = starCanvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, starCanvas.width, starCanvas.height);
  renderStarToContext(ctx, lastParts, {
    cx: 800,
    cy: 745,
    side: 410,
    showAnswerKey: false,
  });
  const titleZh = nameInput.value.trim() || "自訂動物";
  window.openPdfLayoutDialog({
    id: titleZh,
    nameZh: titleZh,
    enName: "",
    starCanvas,
    a4PdfUrl: "",
  });
});

downloadStarBtn.addEventListener("click", () => {
  if (!lastParts) return;
  const c = document.createElement("canvas");
  c.width = 1600;
  c.height = 1450;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, c.width, c.height);
  renderStarToContext(ctx, lastParts, {
    cx: 800,
    cy: 745,
    side: 410,
    showAnswerKey: ansToggle.checked,
  });
  const titleZh = nameInput.value.trim() || "custom";
  const a = document.createElement("a");
  a.href = c.toDataURL("image/png");
  a.download = `six-star-${titleZh}-star.png`;
  a.click();
});

// Preload Shiba Inu preview so teachers immediately see it working? Keep empty invitation with quick sample link.
redraw();
