# 六角星立體動物拼圖 — 輸入圖片技術規範 (`SPEC.md`)

> **核心原則：畫風完全不限！**  
> 水彩、像素、3D 公仔、日系動漫、剪紙、鉛筆素描、扁平插畫、寫實照片通通都可以！  
> 本規範**只定義能讓生成器（`tools/geometry.py` / `web/js/hexagram-engine.js`）正確裁切與對齊摺線接縫的「幾何、背景與構圖技術條件」**，不限制你的美術風格。

---

## 一、生成器如何處理你的圖片？（決定成功與否的 3 個關鍵）

以最常用的 `sideview` 模式為例，生成器會執行以下步驟：

1. **自動去白邊偵測主體外框**（`detect_subject_bbox`）  
   系統會把所有亮度低於閾值（約 RGB < 240）或帶有飽和度的像素視為「主體」。  
   ⚠️ 若背景有雜點、地板陰影、草地、邊框或文字，主體外框會被撐大，導致真正動物縮小、切歪。
2. **將主體置入正四面體「三格連續扇形展開圖」**（`T | B | H`）  
   預設將主體等比例放進 **寬 `1.54s` × 高 `0.92h`** 的區塊，垂直中心對齊 **`y_ratio = 0.45`**（`s` 為三角形邊長，`h = √3/2 × s`）。
3. **沿兩條摺線直接切割，貼入經典 `C1(1)` 十二格六角星**  
   - **`內①`（身體 `b`）**：中心三角形，在 `y = 0.45h` 處寬度約 `0.45s`
   - **`外5`（頭部 `h`）**：右翼三角形，承接主體右側超出 `內①` 的部位
   - **`外4`（尾巴 `t`）**：左翼三角形，承接主體左側超出 `內①` 的部位

因此，**主體本身的寬高比（`寬 ÷ 高`）直接決定了頭與尾會被切進多少內容**：
- **最佳主體寬高比：`1.4 : 1` ～ `2.2 : 1`**（橫向舒展、頭往前伸、尾巴往後展開）→ `內①`、`外5`、`外4` 三格比例最均衡！
- **偏方／偏高（`< 1.25 : 1`）**（例如蹲坐、縮成圓球、高冠禽鳥）→ 寬度受高度上限限制，頭尾區塊會偏小，可用 `--scale` 與 `--y-ratio` 微調補救。
- **極細長（`> 3.8 : 1`）**（例如筆直細蛇）→ 上下留白較多，主體看起來會偏細。

---

## 二、輸入圖片技術規格（側面圖 `sideview`）

只要符合以下 4 個技術條件，一般 AI 生圖、手繪或已去背照片都能直接套版成功：

1. **純白或透明背景**：`#FFFFFF` 純白底（或透明底 PNG），無地板、草地、陰影、邊框與文字。
2. **單一主體純側面朝右**：尾巴在左側 → 身體在中間 → 頭部朝右邊，避免正面、斜視或第二個物件。
3. **橫向舒展比例**：主體外框寬高比建議 **`1.4 : 1` ～ `2.2 : 1`**，避免蹲坐或縮成圓球導致頭尾偏小。
4. **解析度與留白**：橫向 16:9 畫布（比例約 `1.1–2.4:1`），寬度 **≥ 900px**（建議 ≥ 1344px），耳／尾／腳四周留白不裁切。

參考底圖：[`guide_sideview.png`](web/assets/guides/guide_sideview.png)

### `sideview` 必須避開的常見失敗原因

| 失敗現象 | 原因 | 解法 |
| :--- | :--- | :--- |
| 頭／尾區塊幾乎空白 | 動物蹲坐／偏高，寬高比 `< 1.25` | 重生橫向舒展姿勢，或加 `--scale 1.08 --y-ratio 0.42` |
| 動物縮小到看不清楚 | 背景有地板、投影、邊框或角落簽名 | 改純白 `#FFFFFF`／透明底，去除所有雜訊元素 |
| 摺起來頭尾接錯邊 | 動物朝左，或為正面／45° 斜視 | 確認為**純側面朝右**（尾左 → 身中 → 頭右） |
| 邊緣出現灰底或髒線 | 漸層底色或低亮度背景（角落平均亮度 `< 215`） | 確認四角為純白或透明，執行 `validate_input.py` 檢查 |

---

## 三、風格自由的 AI 生圖 Prompt 骨架

以下提示詞**不綁定任何畫風**，只鎖定生成器必備的技術條件。請自行填入 `[STYLE]` 與 `[ANIMAL]`！

### 英文 Prompt 骨架（推薦）

```text
A single [ANIMAL] rendered in [YOUR STYLE, e.g. watercolor / pixel art / 3D clay / anime cel-shading / minimalist ink line art / realistic photo], strict full-body side profile facing RIGHT, standing horizontally with an elongated stance (subject width clearly greater than height, roughly 1.5:1 to 2:1 aspect ratio). Distinct tail extending clearly into the LEFT third, torso in the CENTER third, head extending clearly into the RIGHT third. Avoid compact sitting or curled-up poses. Entire subject fully inside the frame with generous blank margin on all sides. Isolated on a completely pure solid white background (#FFFFFF) or transparent background. No ground, no floor, no cast shadows, no props, no text, no watermark, no frame, no borders. Landscape 16:9 canvas.
```

### 中文 Prompt 骨架

```text
請生成一張單一【動物名稱】的圖片，畫風使用【你想要的畫風，例如：水彩／像素風／3D 公仔／日系動漫／黑白線稿／寫實攝影】。
必須嚴格符合以下套版技術條件：
1. 完整全身純側面像、嚴格面向「右邊」。
2. 姿勢橫向舒展、身體略長（主體寬度明顯大於高度，寬高比約 1.5:1～2:1），避免蹲坐或縮成圓球狀。
3. 尾巴延伸至畫面左側三分之一、身體在中間三分之一、頭部延伸至右側三分之一，且耳朵／尾巴／腳皆不可裁切。
4. 完全純白背景（#FFFFFF）或透明背景，四周保留寬鬆白邊。
5. 禁止出現地面、草地、地板陰影、道具、文字、浮水印、邊框或其他動物。
橫向 16:9 畫布。
```

---

## 四、自動檢查 (`validate_input.py`) 與套版微調

### 1. 檢查圖片是否符合生成器技術規範
```bash
python tools/validate_input.py inputs/animals/your-animal.png --mode sideview
```
工具會檢查並印出：
- 解析度與畫布長寬比
- 四角背景亮度與純淨度
- 左／中／右三區是否皆有主體內容
- **`sideview` 主體外框尺寸與寬高比**（若 `< 1.25` 會提示頭尾區塊可能偏小並給出微調參數建議）

### 2. 套版並依需要微調 `--scale` 與 `--y-ratio`
```bash
# 標準套版
python tools/generate_template.py \
  --input inputs/animals/your-animal.png \
  --mode sideview \
  --id your-animal \
  --name "你的動物" \
  --en-name "Your Animal" \
  --category "自訂分類" \
  --register

# 若頭或尾區塊偏小（例如偏方／偏高的動物），可加大倍率並略微上移中心
python tools/generate_template.py \
  --input inputs/animals/your-animal.png \
  --mode sideview \
  --id your-animal \
  --name "你的動物" \
  --en-name "Your Animal" \
  --category "自訂分類" \
  --scale 1.08 \
  --y-ratio 0.42 \
  --register
```

### 3. 使用 Gemini API 生成（支援自訂 `--style`）
```powershell
# Windows PowerShell
$env:GEMINI_API_KEY="你的_GEMINI_API_KEY"
python tools/generate_with_api.py \
  --id penguin \
  --name "企鵝" \
  --en-name "Penguin" \
  --animal-desc "emperor penguin" \
  --style "minimalist Japanese ink line art" \
  --category "野生動物" \
  --register
```

不指定 `--style` 時不會強加特定風格，預設僅要求清晰適合列印的插圖。

---

<details>
<summary>進階／開發者備註：Python CLI 仍保留隱藏的 <code>fan</code> 與 <code>parts</code> 模式</summary>

一般老師使用 `sideview` 側面圖即可。若設計師想在繪圖軟體中精準對齊摺痕，仍可於本地 CLI 使用：
- `--mode fan`：`2400×1200`（2:1）三格連續展開圖，參考 `inputs/guides/guide_fan.png`（頂點 `O=(0.5W, 0.08H)`、`s=min(W/2.2, H/1.05)`）。
- `--mode parts`：`3000×1000`（3:1 三欄並排 `[尾|身|頭]`）或資料夾含 `tail.png`/`body.png`/`head.png`，參考 `inputs/guides/guide_parts.png`。

</details>
