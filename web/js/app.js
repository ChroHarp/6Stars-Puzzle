/**
 * Main interactive logic for the Six-Star Animal Origami Puzzle Sharing Site.
 */

import { downloadMultiUpPdf } from "./pdf-export.js?v=20261224-2";

const PDF_PREF_KEY = "sixStarPdfLayout";

const FALLBACK_PUZZLES = [
  {
    id: "original-sheep",
    name: "原始經典六角羊",
    enName: "Original Classic Sheep",
    category: "經典原始",
    module: "C1(1)",
    dif: 1.5,
    difficultyLabel: "經典入門",
    description: "忠實重製自《IQ 遊戲大百科》與第 65 屆全國科展國小組第一名《尋找迷失的立體羊》之原始六角羊拼圖！",
    credit: "原作取材自秋山仁《IQ 遊戲大百科》；研究出處：第 65 屆全國科展國小數學組第一名《尋找迷失的立體羊》（高雄市左營區勝利國小 蔡侑倫、顏嘉萱、黃詠諒、鍾明其；指導老師：侯淑芬、謝蕙春）",
    isOriginal: true,
    assets: {
      star: "assets/puzzles/original-sheep/puzzle_star.png",
      a4Png: "assets/puzzles/original-sheep/puzzle_a4.png",
      a4Pdf: "assets/puzzles/original-sheep/puzzle_a4.pdf",
      answerKey: "assets/puzzles/original-sheep/answer_key.png",
      source: "assets/puzzles/original-sheep/preview_source.png",
    },
  },
];

let puzzles = [];
let activeCategory = "全部";
let searchQuery = "";
let currentPuzzle = null;
let currentTab = "star";

const galleryEl = document.getElementById("puzzle-grid");
const filtersEl = document.getElementById("category-filters");
const searchInput = document.getElementById("search-input");
const noticeEl = document.getElementById("file-notice");
const dialog = document.getElementById("puzzle-dialog");
const dialogTitle = document.getElementById("dialog-title");
const dialogImg = document.getElementById("dialog-img");
const dialogNote = document.getElementById("dialog-note");
const dialogPdf = document.getElementById("dialog-pdf");
const dialogPng = document.getElementById("dialog-png");
const dialogPrint = document.getElementById("dialog-print");
const dialogClose = document.getElementById("dialog-close");
const tabButtons = Array.from(document.querySelectorAll(".tab-btn"));
const toastEl = document.getElementById("toast");

// PDF layout picker dialog elements
const pdfDialog = document.getElementById("pdf-layout-dialog");
const pdfForm = document.getElementById("pdf-layout-form");
const pdfAnimalEl = document.getElementById("pdf-dialog-animal");
const pdfCloseBtn = document.getElementById("pdf-dialog-close");
const pdfCancelBtn = document.getElementById("pdf-cancel-btn");
const pdfConfirmBtn = document.getElementById("pdf-confirm-download");
const pdfRadios = Array.from(document.querySelectorAll('input[name="pdf-per-page"]'));

let pendingPdfTarget = null;

function getSavedPdfLayout() {
  try {
    const val = localStorage.getItem(PDF_PREF_KEY);
    if (val === "1" || val === "2" || val === "3") return val;
  } catch {
    // Ignore storage errors in private browsing
  }
  return "1";
}

function savePdfLayout(val) {
  try {
    localStorage.setItem(PDF_PREF_KEY, String(val));
  } catch {
    // Ignore storage errors
  }
}

function syncLayoutSelectionUI() {
  pdfRadios.forEach((radio) => {
    radio.closest(".layout-option")?.classList.toggle("is-selected", radio.checked);
  });
}

function openPdfLayoutDialog(target) {
  pendingPdfTarget = target;
  pdfAnimalEl.textContent = target.enName ? `${target.nameZh}（${target.enName}）` : target.nameZh;
  const saved = getSavedPdfLayout();
  pdfRadios.forEach((radio) => {
    radio.checked = radio.value === saved;
  });
  syncLayoutSelectionUI();
  pdfConfirmBtn.disabled = false;
  pdfConfirmBtn.textContent = "立即下載 PDF";
  pdfDialog.showModal();
}

// Allow customizer.js to open the exact same layout dialog
window.openPdfLayoutDialog = openPdfLayoutDialog;

pdfRadios.forEach((radio) => radio.addEventListener("change", syncLayoutSelectionUI));
pdfCloseBtn.addEventListener("click", () => pdfDialog.close());
pdfCancelBtn.addEventListener("click", () => pdfDialog.close());

pdfForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!pendingPdfTarget) return;
  const selected = pdfRadios.find((r) => r.checked)?.value || "1";
  const perPage = Number(selected);
  savePdfLayout(perPage);

  pdfConfirmBtn.disabled = true;
  pdfConfirmBtn.textContent = "產生 PDF 中…";
  try {
    await downloadMultiUpPdf({ ...pendingPdfTarget, perPage });
    pdfDialog.close();
    showToast(`已下載「${pendingPdfTarget.nameZh}」一頁 ${perPage} 張 A4 PDF`);
  } catch (err) {
    console.error("PDF export failed:", err);
    showToast("產生 PDF 時發生錯誤，請再試一次");
    pdfConfirmBtn.disabled = false;
    pdfConfirmBtn.textContent = "立即下載 PDF";
  }
});

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add("is-show");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toastEl.classList.remove("is-show"), 2200);
}

async function loadPuzzles() {
  try {
    const res = await fetch("data/puzzles.json", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    puzzles = Array.isArray(data.puzzles) ? data.puzzles : FALLBACK_PUZZLES;
  } catch (err) {
    console.warn("Unable to fetch data/puzzles.json:", err);
    puzzles = FALLBACK_PUZZLES;
    if (window.location.protocol === "file:") {
      noticeEl.hidden = false;
    }
  }
  renderFilters();
  renderGallery();
}

function renderFilters() {
  const categories = ["全部", ...new Set(puzzles.map((p) => p.category).filter(Boolean))];
  filtersEl.innerHTML = "";
  categories.forEach((cat) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pill" + (cat === activeCategory ? " is-active" : "");
    btn.textContent = cat;
    btn.setAttribute("aria-pressed", String(cat === activeCategory));
    btn.addEventListener("click", () => {
      activeCategory = cat;
      renderFilters();
      renderGallery();
    });
    filtersEl.appendChild(btn);
  });
}

function renderGallery() {
  const q = searchQuery.trim().toLowerCase();
  const filtered = puzzles.filter((p) => {
    const matchCat = activeCategory === "全部" || p.category === activeCategory;
    const matchQ =
      !q ||
      (p.name && p.name.toLowerCase().includes(q)) ||
      (p.enName && p.enName.toLowerCase().includes(q)) ||
      (p.category && p.category.toLowerCase().includes(q)) ||
      (p.description && p.description.toLowerCase().includes(q));
    return matchCat && matchQ;
  });

  galleryEl.innerHTML = "";
  if (filtered.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.textContent = "找不到符合條件的動物拼圖，試試其他關鍵字或分類！";
    galleryEl.appendChild(empty);
    return;
  }

  for (const p of filtered) {
    const card = document.createElement("article");
    card.className = "puzzle-card";

    const media = document.createElement("div");
    media.className = "card-media";
    media.addEventListener("click", () => openDialog(p));

    const badge = document.createElement("span");
    badge.className = "card-badge" + (p.isOriginal ? " is-original" : "");
    badge.textContent = p.isOriginal ? "原始經典" : p.category;
    media.appendChild(badge);

    const img = document.createElement("img");
    img.src = p.assets.star;
    img.alt = `${p.name} 六角星立體拼圖預覽`;
    img.width = 480;
    img.height = 435;
    img.loading = "lazy";
    media.appendChild(img);

    const body = document.createElement("div");
    body.className = "card-body";

    const titleRow = document.createElement("div");
    titleRow.className = "card-title-row";
    const h3 = document.createElement("h3");
    h3.textContent = p.name;
    const en = document.createElement("span");
    en.className = "card-en";
    en.textContent = p.enName || "";
    titleRow.append(h3, en);

    const desc = document.createElement("p");
    desc.className = "card-desc";
    desc.textContent = p.description || "";

    const meta = document.createElement("div");
    meta.className = "card-meta";
    meta.innerHTML = `
      <span class="meta-chip">模組 ${p.module || "C1(1)"}</span>
      <span class="meta-chip">DIF ${p.dif ?? 1.5}</span>
      <span class="meta-chip">A4 直印</span>
    `;

    const actions = document.createElement("div");
    actions.className = "card-actions";

    const previewBtn = document.createElement("button");
    previewBtn.type = "button";
    previewBtn.className = "btn btn-secondary btn-sm btn-preview";
    previewBtn.textContent = "預覽與教師謎底";
    previewBtn.addEventListener("click", () => openDialog(p));

    const pdfBtn = document.createElement("button");
    pdfBtn.type = "button";
    pdfBtn.className = "btn btn-primary btn-sm";
    pdfBtn.textContent = "下載 PDF";
    pdfBtn.addEventListener("click", () => {
      openPdfLayoutDialog({
        id: p.id,
        nameZh: p.name,
        enName: p.enName || "",
        starUrl: p.assets.star,
        a4PdfUrl: p.assets.a4Pdf,
      });
    });

    const pngLink = document.createElement("a");
    pngLink.className = "btn btn-secondary btn-sm";
    pngLink.href = p.assets.star;
    pngLink.download = `six-star-${p.id}.png`;
    pngLink.textContent = "下載六角星 PNG";

    actions.append(previewBtn, pdfBtn, pngLink);
    body.append(titleRow, desc, meta, actions);
    card.append(media, body);
    galleryEl.appendChild(card);
  }
}

function openDialog(puzzle) {
  currentPuzzle = puzzle;
  currentTab = "star";
  dialogTitle.textContent = `${puzzle.name}（${puzzle.enName || puzzle.id}）`;
  dialogPng.href = puzzle.assets.star;
  dialogPng.download = `six-star-${puzzle.id}.png`;
  updateDialogTab();
  dialog.showModal();
}

dialogPdf.addEventListener("click", () => {
  if (!currentPuzzle) return;
  openPdfLayoutDialog({
    id: currentPuzzle.id,
    nameZh: currentPuzzle.name,
    enName: currentPuzzle.enName || "",
    starUrl: currentPuzzle.assets.star,
    a4PdfUrl: currentPuzzle.assets.a4Pdf,
  });
});

function updateDialogTab() {
  if (!currentPuzzle) return;
  tabButtons.forEach((btn) => {
    const active = btn.dataset.tab === currentTab;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
  });

  if (currentTab === "star") {
    dialogImg.src = currentPuzzle.assets.star;
    dialogImg.alt = `${currentPuzzle.name} 學生用拼圖正面`;
    dialogNote.textContent = "學生用正面圖：沿黑色外框剪下，並剪開上方紅色虛線缺口，挑戰找出正確的三個部位！";
  } else if (currentTab === "answer") {
    dialogImg.src = currentPuzzle.assets.answerKey;
    dialogImg.alt = `${currentPuzzle.name} 教師用謎底提示圖`;
    dialogNote.textContent = "教師用謎底（C1(1) 唯一解）：橙色「內① 身體」、綠色「外5 頭部」、藍色「外4 尾巴」。請先摺成 P1 平行四邊形展開圖再合攏。";
  } else {
    dialogImg.src = currentPuzzle.assets.source;
    dialogImg.alt = `${currentPuzzle.name} 原始參考圖`;
    dialogNote.textContent = currentPuzzle.isOriginal
      ? "取自第 65 屆全國科展簡報之原始六角羊實體照片（經透視校正並轉為黑白線稿）。"
      : "符合 SPEC.md 規範之側面原圖：純白底、面向右、尾左身中頭右。";
  }
}

tabButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    currentTab = btn.dataset.tab;
    updateDialogTab();
  });
});

dialogClose.addEventListener("click", () => dialog.close());

dialogPrint.addEventListener("click", () => {
  if (!currentPuzzle) return;
  const win = window.open("", "_blank");
  if (!win) {
    showToast("瀏覽器攔截了列印視窗，請改按「下載 PNG」或「下載 PDF」");
    return;
  }
  win.document.write(
    `<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8"><title>${currentPuzzle.name} A4 列印</title>` +
    `<style>@page{size:A4;margin:0}body{margin:0;display:grid;place-items:center}img{width:210mm;height:297mm;object-fit:contain}</style>` +
    `</head><body><img src="${new URL(currentPuzzle.assets.a4Png, window.location.href).href}" onload="window.print()"></body></html>`
  );
  win.document.close();
});

// Fallback for browsers without <dialog closedby="any"> support (e.g. Safari)
if (!("closedBy" in HTMLDialogElement.prototype)) {
  [dialog, pdfDialog].forEach((dlg) => {
    dlg.addEventListener("click", (event) => {
      if (event.target !== dlg) return;
      const rect = dlg.getBoundingClientRect();
      const isDialogContent =
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width;
      if (isDialogContent) return;
      dlg.close();
    });
  });
}

// Search input
searchInput.addEventListener("input", () => {
  searchQuery = searchInput.value;
  renderGallery();
});

// Copy prompt / CLI buttons
document.querySelectorAll("[data-copy-target]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const target = document.getElementById(btn.dataset.copyTarget);
    if (!target) return;
    try {
      await navigator.clipboard.writeText(target.textContent.trim());
      showToast("已複製到剪貼簿！");
    } catch {
      const range = document.createRange();
      range.selectNodeContents(target);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      showToast("已選取文字，請按 Ctrl+C 複製");
    }
  });
});

loadPuzzles();
