# 六角星立體動物拼圖｜數學摺紙教材分享站

🌐 **線上分享站（立即瀏覽與下載）**：[https://six-star-animals.netlify.app](https://six-star-animals.netlify.app)

將平面的六角星紙片剪開一道缺口，就能摺成**正四面體**，並讓其中的三個面無縫接成一隻完整的立體動物！  
本專案提供**前端教材分享網頁**、**免安裝線上套版工具**、**本地 Python 模板產生引擎**，以及完整的 **AI 生圖規範與自動化流程**，方便老師、家長與開發者下載列印或自由擴充任何動物造型。

---

## 🏆 作品出處與致謝

本專案的數學結構、圖格配置（經典 `C1(1)` 唯一解模組）與摺紙理論，完全依據以下科展研究與經典謎題製作：

- **科展研究**：中華民國第 65 屆中小學科學展覽會 **國小組數學科第一名**  
  **[《尋找迷失的立體羊－解構六角星拼圖之研究》](https://www.ntsec.edu.tw/science/detail.aspx?a=21&cat=53&sid=22384)**（作品編號：`080405`）
- **原始科展說明書下載**：[臺灣網路科教館－尋找迷失的立體羊－解構六角星拼圖之研究](https://www.ntsec.edu.tw/science/detail.aspx?a=21&cat=53&sid=22384)
- **研究學校**：高雄市左營區勝利國民小學
- **作者同學**：**蔡侑倫、顏嘉萱、黃詠諒、鍾明其**
- **指導老師**：**侯淑芬 老師、謝蕙春 老師**
- **原始謎題**：秋山仁（2013）《IQ 遊戲大百科第 1 冊》，天下雜誌

> 本專案僅作教育推廣與數學摺紙教學分享使用，引用或改作請保留原始研究團隊與指導老師署名。

---

## ✨ 內建教材內容（共 18 款）

- **經典原始版（1 款）**：`原始經典六角羊`（自科展簡報原圖進行 12 格逐片透視校正與去陰影，轉為清晰黑白可影印線稿）
- **十二生肖完整系列（12 款）**：`子鼠`、`丑牛`、`寅虎`、`卯兔`、`辰龍`、`巳蛇`、`午馬`、`未羊`、`申猴`、`酉雞`、`戌狗`、`亥豬`
- **精選動物系列（5 款）**：`柴犬`、`三花貓`、`水豚`、`台灣黑熊`、`三角龍`

每款皆提供：
- **純六角星 PNG**（`puzzle_star.png`）：方便放進簡報、考卷、學習單或自行排版
- **A4 可列印學習單 PDF / PNG**（`puzzle_a4.pdf` / `puzzle_a4.png`）：300 DPI，含剪摺說明與姓名欄
- **教師用謎底提示圖**（`answer_key.png`）：清楚標示 `內① 身體`、`外5 頭部`、`外4 尾巴`

---

## 🚀 快速預覽分享網頁

由於網頁使用 ES Modules 與 `fetch('data/puzzles.json')`，請用本地靜態伺服器開啟（不要直接雙擊 `index.html`）：

```bash
git clone https://github.com/ChroHarp/6Stars-Puzzle.git
cd 6Stars-Puzzle
python -m http.server 8080 -d web
```

打開瀏覽器前往 `http://localhost:8080` 即可瀏覽、篩選、檢視教師謎底與下載所有教材。

> **GitHub Pages 部署**：將 `web/` 資料夾設定為 GitHub Pages 發佈來源（或搭配 GitHub Actions 部署 `./web`），即可成為純靜態免後端的公開教材分享網站！

---

## 🛠️ 三種方式，自己生成喜歡的動物模板

### 方式一：免安裝・直接用瀏覽器線上套版（最簡單）

1. 準備一張符合下方規範的動物側面圖（純白底、完整全身朝右）。
2. 打開分享網頁，滑到 **「免安裝・線上自己套版」** 區塊。
3. 將圖片拖曳進虛線框，可即時預覽效果、微調動物大小、勾選顯示教師謎底框。
4. 直接點選 **「下載六角星 PNG」** 或 **「下載 A4 學習單 PNG」**（所有運算皆在瀏覽器本地完成，不會上傳圖片）。

---

### 方式二：用本地 Python 引擎產生高畫質 PDF 與註冊到網頁

#### 1. 安裝環境需求（需 Python 3.10+）

```bash
pip install -r requirements.txt
```

#### 2. 準備一張符合「生成器技術規範」的動物圖

**畫風完全不限**（水彩、像素、3D、動漫、線稿或照片皆可），只要符合讓生成器正確裁切與對接的條件（純白／透明底、單一主體側面朝右、橫向舒展寬高比約 `1.4–2.2:1`），存到 `inputs/animals/<slug>.png`。

以下為**只鎖定技術條件、畫風自由替換**的通用英文 Prompt 骨架：

```text
A single [ANIMAL] rendered in [YOUR STYLE, e.g. watercolor / pixel art / 3D clay / anime / ink line art / realistic photo], strict full-body side profile facing RIGHT, standing horizontally with an elongated stance (subject width clearly greater than height, roughly 1.5:1 to 2:1 aspect ratio). Distinct tail extending clearly into the LEFT third, torso in the CENTER third, head extending clearly into the RIGHT third. Avoid compact sitting or curled-up poses. Entire subject fully inside the frame with generous blank margin on all sides. Isolated on a completely pure solid white background (#FFFFFF) or transparent background. No ground, no floor, no cast shadows, no props, no text, no watermark, no frame, no borders. Landscape 16:9 canvas.
```

> 中文 Prompt 骨架與另外兩種進階模式（`fan` / `parts`）說明請參閱 [`SPEC.md`](SPEC.md)。

#### 3. 驗證圖片是否符合規範

```bash
python tools/validate_input.py inputs/animals/red-panda.png --mode sideview
```

檢查項目包含：解析度（建議 ≥ 1200px）、長寬比、純白背景清潔度、左／中／右三區內容，以及 **`sideview` 主體寬高比**（若 `< 1.25` 會提示頭尾區塊可能偏小）。

#### 4. 一鍵生成模板並自動登記到分享網頁

```bash
python tools/generate_template.py \
  --input inputs/animals/red-panda.png \
  --mode sideview \
  --id red-panda \
  --name "小熊貓" \
  --en-name "Red Panda" \
  --category "野生動物" \
  --register
```

若個別動物偏方／偏高，導致頭（`外5`）或尾（`外4`）切到偏少，可加上 `--scale` 與 `--y-ratio` 微調（線上套版工具則直接拖動「動物大小微調」滑桿）：

```bash
python tools/generate_template.py --input inputs/animals/my-animal.png --mode sideview --id my-animal --name "我的動物" --en-name "My Animal" --category "野生動物" --scale 1.08 --y-ratio 0.42 --register
```

Windows PowerShell 單行版本：

```powershell
python tools/generate_template.py --input inputs/animals/red-panda.png --mode sideview --id red-panda --name "小熊貓" --en-name "Red Panda" --category "野生動物" --register
```

執行後會在 `web/assets/puzzles/red-panda/` 產出：
- `puzzle_star.png`（純六角星 PNG）
- `puzzle_a4.pdf`（300 DPI A4 可列印學習單）
- `puzzle_a4.png`（A4 圖片版）
- `answer_key.png`（教師用謎底提示圖）
- `preview_source.png`（原圖縮圖）

並自動寫入 `web/data/puzzles.json`，重新整理網頁就能看到新動物卡片！

---

### 方式三：Gemini API 自動化 / 本地 AI Agent 一句話製作

#### A. 使用 Gemini API 一條龍生圖 → 驗證 → 套版

```bash
pip install google-genai
```

```powershell
# Windows PowerShell（--style 可自由填入畫風，或省略）
$env:GEMINI_API_KEY="你的_GEMINI_API_KEY"
python tools/generate_with_api.py --id penguin --name "企鵝" --en-name "Penguin" --animal-desc "emperor penguin" --style "watercolor" --category "野生動物" --register
```

```bash
# macOS / Linux
export GEMINI_API_KEY="你的_GEMINI_API_KEY"
python tools/generate_with_api.py --id penguin --name "企鵝" --en-name "Penguin" --animal-desc "emperor penguin" --style "watercolor" --category "野生動物" --register
```

#### B. 使用本地 AI Agent（Antigravity / Claude Code / Cursor / Gemini CLI）

本專案已內建 [`AGENTS.md`](AGENTS.md) 與 [`SPEC.md`](SPEC.md) 工作流規範，直接對你的 Agent 說：

> 「請閱讀 `SPEC.md` 與 `AGENTS.md`，幫我新增一隻**台灣石虎**（`leopard-cat`，分類：`台灣特有`）的六角星拼圖並登記到分享頁。」

Agent 就會自動完成生圖、驗證、套版、登記與視覺檢查。

---

## 📐 圖片模式與規範速查表

| 模式 (`--mode`) | 適用情境 | 建議比例 / 尺寸 | 空白參考底圖 |
| :--- | :--- | :--- | :--- |
| **`sideview`**（推薦） | 通用 AI 生圖、手繪側面像 | 16:9 或 4:3（建議 `1344×756` 以上） | [`guide_sideview.png`](web/assets/guides/guide_sideview.png) |
| **`fan`** | 手動控制動物跨摺線精準位置 | 2:1（`2400×1200`） | [`guide_fan.png`](web/assets/guides/guide_fan.png) |
| **`parts`** | 尾｜身｜頭三張獨立圖精修 | 3:1（`3000×1000`）或資料夾含 `tail/body/head.png` | [`guide_parts.png`](web/assets/guides/guide_parts.png) |

**三大技術鐵則（畫風完全不限）**：
1. **純白背景 `#FFFFFF`**（或透明底），無草地、陰影、邊框或文字，確保自動去白邊不誤判。
2. **單一主體嚴格面向右邊**：尾巴在左 → 身體在中 → 頭部在右，耳／尾／腳皆不裁切。
3. **橫向舒展比例**：`sideview` 主體外框寬高比建議 **`1.4–2.2 : 1`**（避免蹲坐／縮球導致頭尾切太少）。

---

## 🧩 數學原理簡介（為什麼摺起來不會有白縫？）

`tools/geometry.py` 與前端 `web/js/hexagram-engine.js` 皆實作了科展驗證過的 **`C1(1)` 唯一解配置**：
- 12 格分佈：**3 個頭部、5 個身體、3 個尾巴、1 個空白格**
- 唯一謎底三格：**`內①`（身體）**、**`外5`（頭部）**、**`外4`（尾巴）**
- 程式在 `sideview` 模式下會將完整動物先置於**正四面體三格連續扇形展開圖**上再沿摺線精準切割，因此摺成 `P1` 平行四邊形展開圖再合攏後，**兩條接縫處 100% 像素連續對齊**！

---

## 📁 專案目錄結構

```text
6Stars-Puzzle/
├── inputs/
│   ├── animals/                 # 符合規範的動物原圖 PNG
│   └── guides/                  # 空白參考底圖 (sideview / fan / parts)
├── tools/
│   ├── geometry.py              # C1(1) 六角星幾何與無縫展開圖切片核心
│   ├── generate_guides.py       # 產生參考底圖 PNG
│   ├── validate_input.py        # 輸入圖片規範驗證器
│   ├── generate_template.py     # 生成純六角星 PNG、A4 PDF/PNG 與謎底圖
│   ├── generate_with_api.py     # Gemini API 一條龍自動生圖與套版
│   └── extract_original_sheep.py # 校正重製原始經典六角羊
├── web/                         # 純靜態前端分享站
│   ├── index.html
│   ├── css/style.css
│   ├── js/
│   │   ├── app.js               # 藝廊、篩選、預覽彈窗、下載邏輯
│   │   ├── customizer.js        # 瀏覽器即時拖曳套版介面
│   │   └── hexagram-engine.js   # 前端 Canvas 六角星切片引擎
│   ├── data/puzzles.json        # 所有已註冊拼圖清單
│   └── assets/
│       ├── guides/              # 網頁用參考底圖
│       └── puzzles/<id>/        # 每隻動物的星圖、A4 PDF/PNG、謎底圖、原圖
├── SPEC.md                      # 完整 AI 生圖規範與提示詞
├── AGENTS.md                    # 本地 AI Agent 自動製作指令規範
└── requirements.txt             # Python 相依套件 (Pillow)
```

---

## 🤝 歡迎貢獻更多動物！

歡迎老師與創客發 Pull Request 分享新的動物模板（如海洋生物、台灣特有種、節慶主題等）：
1. 把原圖放到 `inputs/animals/<slug>.png`
2. 確認通過 `validate_input.py`
3. 執行 `generate_template.py --register` 生成完整教材包並檢查 `answer_key.png`
4. 提交 PR！

---

## 📄 授權與聲明

本專案原始碼採 MIT 授權；原始六角羊謎題概念與科展理論著作權歸原作者（秋山仁《IQ 遊戲大百科》與高雄市左營區勝利國小研究團隊）所有，請僅用於非營利教育教學與推廣分享。
