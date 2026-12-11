# tata-guide 作業說明（給 Claude）

使用者是教練，用 `docs/index.html` 做《塔塔冒險隊》一對一攻略。回覆使用繁體中文。

## 「塔塔有更新，幫我抓」的流程

1. 跑 `python3 data/build_db.py`（上游 repo 會 clone 到 repo 外的 `../_upstream`；沒有 Pillow 就 `pip install pillow --break-system-packages`）。
2. 讀 `docs/data/changes.md`：
   - 新增的塔塔／首領若 `zh` 是空的 → 用使用者的 Chrome 開 https://stageguidehub.com/zh-TW/ ，抓 `/assets/main-*.js`，用正規式 `([\w-]+):\{name:\`([^\`]+)\`` 取出 `slug=中文名`，補進 `data/zh_names.txt`（別名在 `#aliases` 區，格式 `slug~別名`），再跑一次建置。
   - 若使用者提供了更新公告（新塔塔、平衡調整、新賽季、新道館階數），把攻略知識類的變動寫進 `data/curated.json`（例如強度榜、道館徽章、臭潮規則），不要改上游產生的欄位。
   - 臭潮賽季切換時，確認 `horde.currentSeason` 是否已是新賽季；上游還沒更新就在報告中說明。
3. 把 changes.md 的重點用中文摘要給使用者確認，確認後再 commit、push（push 後 GitHub Pages 約 1～2 分鐘生效）。
4. 若工具需要配合新資料調整（例如新模式），改 `docs/index.html`，`APP_VERSION` 加一版，README 版本紀錄補上。

## 原則

- 使用者的攻略資料（學生、注意事項）不在 repo 裡，存在使用者瀏覽器與 Firebase；不要把任何學生資料寫進 repo。
- `tata_db.json` 的 `id` 是英文 slug，工具與學生資料以它為鍵，不要改名；上游改名時在報告中提醒。
- 社群陣容是玩家自行回報，介面與報告都不要說成官方或已驗證。
