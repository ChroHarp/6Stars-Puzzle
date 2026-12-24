# AGENTS.md — 本地 AI Agent 自動製作六角星動物拼圖指引

當使用者要求「幫我新增一隻＜動物＞」、「做一個＜動物＞的六角星拼圖」或「把這張圖片做成拼圖模板」時，請依以下標準流程執行：

1. **閱讀規範**：遵循 `SPEC.md` 的**生成器技術規範**（畫風完全自由，只約束能順利套版與無縫接合的幾何／背景條件）：
   - 單一動物完整純側面像、**嚴格朝右**（左尾 → 中身 → 右頭）
   - 橫向舒展姿勢，主體外框寬高比建議 **`1.4:1～2.2:1`**（避免蹲坐／縮球導致頭尾切太少）
   - 純白背景 `#FFFFFF`（或透明底）、無地板、無陰影、無文字、無邊框、四周留白
   - 橫向 16:9 畫布（寬度 ≥ 900px，建議 `1344×756` 或 `1600×900` 以上）

2. **取得圖片**：
   - 若環境有生圖工具：生成符合規範的圖片，存為 `inputs/animals/<slug>.png`（PNG 格式）。
   - 若環境沒有生圖工具但已設定 `GEMINI_API_KEY`：改用 `python tools/generate_with_api.py --id <slug> --name "<中文>" --en-name "<English>" --animal-desc "<英文描述>" --category "<分類>" --register`。
   - 若使用者已提供圖片：先複製至 `inputs/animals/<slug>.png`。

3. **驗證圖片**：
   ```bash
   python tools/validate_input.py inputs/animals/<slug>.png --mode sideview
   ```
   若出現 `[ERROR]`（解析度過低或背景過暗），必須修正或重新生成後才能繼續。

4. **產生模板並登記到分享頁**：
   ```bash
   python tools/generate_template.py \
     --input inputs/animals/<slug>.png \
     --mode sideview \
     --id <slug> \
     --name "<中文名稱>" \
     --en-name "<English Name>" \
     --category "<分類：萌寵/野生動物/台灣特有/恐龍/海洋動物/...>" \
     --register
   ```

5. **視覺檢查（不可省略）**：
   - 檢查 `web/assets/puzzles/<slug>/puzzle_star.png` 與 `answer_key.png`
   - 確認無文字重疊、無裁切、紅色缺口清晰、三個謎底格（`內① 身體`、`外5 頭部`、`外4 尾巴`）皆包含明顯的動物部位。
   - 若頭（`外5`）或尾（`外4`）偏小，可重新執行 `generate_template.py` 並加上 `--scale 1.08 --y-ratio 0.42` 微調（或依 `SPEC.md` 調整為更橫向舒展的姿勢）。

6. **補充提醒**：
   - 不要修改 `tools/geometry.py` 中 `C1_1_CELLS` 的頂點順序（已驗證與第 65 屆全國科展原作品及 P1 展開圖 100% 吻合）。
   - 保留 `web/data/puzzles.json` 中第一筆 `original-sheep`（原始經典六角羊）。
