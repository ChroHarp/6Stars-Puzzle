# 六角星立體動物拼圖 — AI 生圖規範與套版指南 (`SPEC.md`)

> 理論基礎：中華民國第 65 屆中小學科學展覽會國小數學組第一名作品《尋找迷失的立體羊－解構六角星拼圖之研究》（經典 `C1(1)` 唯一解模組，包含 3 個頭部、5 個身體、3 個尾巴與 1 個空白格）。

這份規範讓任何老師都能使用 **Gemini API**、**ChatGPT / Gemini 網頁版**、**Midjourney** 或 **本地 AI Agent（Antigravity、Claude Code、Cursor 等）**，產出可以直接套入六角星拼圖模板、摺起來 **頭、身、尾無縫接在一起** 的動物插圖！

---

## 一、為什麼圖片需要規範？（3 分鐘數學原理）

經典 `C1(1)` 六角星拼圖由 12 個正三角形組成，謎底只有 3 個三角形能摺成一隻完整的立體動物：

| 格子編號 | 位置 | 對應部位 | 摺法說明 |
| :--- | :--- | :--- | :--- |
| **`內①`** | 上左內圈 | **身體 (Body)** | 基準面（不動），頂點朝六角星中心 `O` |
| **`外5`** | 右側外角 | **頭部 (Head)** | 透過 **P1 平行四邊形展開圖** 摺至 `內②`，左側接身體 |
| **`外4`** | 右下外角 | **尾巴 (Tail)** | 透過 **P1 平行四邊形展開圖** 摺至 `內③`，右側接身體 |
| `外1` | 上左外角 | **空白格** | 保持全白，作為視覺干擾與留白 |
| 其餘 8 格 | 內外圈 | **干擾圖** | 自動旋轉擺放 2 個假頭、4 個假身體、2 個假尾巴 |

因為摺成正四面體後，三片三角形會沿著共用的摺線（`內①↔外5` 與 `內①↔外4`）**連續接起來形成一整隻動物**，所以我們的程式會把動物展開圖精準切進這三片三角形中，**保證摺痕處 100% 像素對齊、不會出現白縫**！

---

## 二、三種支援的輸入圖片模式

| 模式 (`--mode`) | 推薦對象 | 建議尺寸與比例 | 輔助參考底圖 |
| :--- | :--- | :--- | :--- |
| **`sideview`**（最推薦） | 老師日常使用 Gemini / ChatGPT / API 生圖 | `1600×900`（16:9 或 4:3 橫圖，寬度 ≥ 900px） | [`guide_sideview.png`](web/assets/guides/guide_sideview.png) |
| **`fan`**（進階連續展開） | 想手動調整動物在摺線上的精準位置 | `2400×1200`（2:1，三格扇形展開圖） | [`guide_fan.png`](web/assets/guides/guide_fan.png) |
| **`parts`**（分片精修） | 設計師分別繪製尾／身／頭三張圖 | `3000×1000`（3:1 三欄並排）或資料夾含 `tail.png`, `body.png`, `head.png` | [`guide_parts.png`](web/assets/guides/guide_parts.png) |

### 圖片品質硬性規範（必看！）

1. **背景必須純白或透明**：`#FFFFFF` 純白底，四角無邊框、無漸層、無陰影、無草地或地板。
2. **方向固定朝「右」**：動物完整側面站立，**尾巴在左側 → 身體在中間 → 頭部與臉朝右邊**。
3. **構圖完整且留白**：耳朵、尾巴尖、腳底都不可被圖片邊緣裁切，四周保留乾淨白邊。
4. **輪廓清晰粗黑、適合影印**：建議繪本風扁平柔和上色搭配深色描邊，這樣無論彩色列印或學校黑白影印機都非常清楚。
5. **禁止雜訊元素**：不可有文字、浮水印、對話框、背景道具、地面陰影或第二隻動物。

---

## 三、可直接複製的 AI 生圖提示詞 (Prompts)

### 1. 通用英文提示詞（效果最穩定，推薦 Gemini / ChatGPT / API）

把 `[ANIMAL DESCRIPTION]` 換成你想要的動物英文描述，例如 `cute fluffy red panda`（小熊貓）、`cheerful orange fox`（橘色狐狸）、`friendly baby stegosaurus dinosaur`（劍龍）：

```text
A charming storybook children's illustration of a single [ANIMAL DESCRIPTION], full body side profile strictly facing RIGHT, standing naturally on all feet on a horizontal invisible baseline. Pure solid white background (#FFFFFF) with generous blank margin around the animal. Distinct clearly separated tail on the LEFT third, torso and legs in the CENTER third, cute expressive head and ears/features on the RIGHT third. Clean bold dark brown/charcoal ink outlines with soft flat pastel colors so it looks crisp in both color printing and black-and-white school photocopiers. No ground, no grass, no floor shadows, no props, no text, no watermark, no frame, no borders. Landscape 16:9 composition.
```

### 2. 中文提示詞（適合 Gemini 網頁版 / ChatGPT 對話）

```text
請幫我畫一張適合國小教室教材的可愛繪本風插圖：一隻【動物名稱，例如：台灣石虎】，完整全身側面像、嚴格面向「右邊」站立。背景必須是完全純白 (#FFFFFF)，四周保留寬鬆白邊。構圖上請讓尾巴在畫面左側三分之一、身體與四肢在中間三分之一、可愛的頭與耳朵在右側三分之一。使用清楚粗黑的深色描邊搭配柔和扁平粉彩配色，讓彩色列印和黑白影印都很清楚。不要畫地板、草地、陰影、道具、文字、浮水印或邊框。橫向 16:9 比例。
```

### 3. 給本地 AI Agent（Antigravity / Claude Code / Cursor）的一句話指令

把本專案開在你的 Agent 工作區，直接對它說：

```text
請閱讀 SPEC.md 與 AGENTS.md，幫我生成一隻「企鵝」(penguin, 分類：極地動物) 的符合規範動物圖，檢查通過後套用成六角星立體拼圖並登記到分享網頁。
```

---

## 四、本地驗證與套版指令（Python CLI）

### 安裝需求
```bash
pip install -r requirements.txt
# 若要使用 Gemini API 自動生圖，再安裝：
pip install google-genai
```

### 步驟 1：檢查圖片是否符合規範
```bash
python tools/validate_input.py inputs/animals/your-animal.png --mode sideview
```
看到 `[PASS]` 或 `[PASS*]` 就代表可以套版！

### 步驟 2：一鍵生成 A4 PDF、PNG 學習單、謎底圖並登記到網頁
```bash
python tools/generate_template.py \
  --input inputs/animals/your-animal.png \
  --mode sideview \
  --id your-animal \
  --name "你的動物" \
  --en-name "Your Animal" \
  --category "萌寵" \
  --register
```

輸出會自動寫入 `web/assets/puzzles/<id>/`：
- `puzzle_a4.pdf`（300 DPI A4 可直接列印學習單）
- `puzzle_a4.png`（A4 高畫質圖檔）
- `puzzle_star.png`（六角星預覽圖）
- `answer_key.png`（教師用謎底提示圖，標示 `內①`、`外5`、`外4`）
- `preview_source.png`（原始動物縮圖）

### 步驟 3（選用）：用 Gemini API 一條龍自動生圖＋驗證＋套版
```powershell
# Windows PowerShell
$env:GEMINI_API_KEY="你的_GEMINI_API_KEY"
python tools/generate_with_api.py --id penguin --name "企鵝" --en-name "Penguin" --animal-desc "cute fluffy emperor penguin" --category "野生動物" --register
```

```bash
# macOS / Linux
export GEMINI_API_KEY="你的_GEMINI_API_KEY"
python tools/generate_with_api.py --id penguin --name "企鵝" --en-name "Penguin" --animal-desc "cute fluffy emperor penguin" --category "野生動物" --register
```

---

## 五、不裝 Python 也能做嗎？

可以！直接打開線上分享頁（或本地執行 `python -m http.server 8080 -d web`），滑到 **「線上自己套版」** 區塊，把你用 Gemini / ChatGPT 生好的圖片拖曳進去，瀏覽器就會即時套用並產生高畫質 A4 可列印學習單 PNG 下載！
