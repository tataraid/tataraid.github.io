# 塔塔冒險隊 攻略小隊

《塔塔冒險隊》（Clash of Critters）朋友小隊共用的攻略與養成規劃工具：每人一份玩家檔案，大家一起編輯攻略庫與養成規劃，背後接一份整理好的遊戲資料庫。只有名單上的 Gmail 能登入。

- 正式服：https://dinghantsai.github.io/tata-guide/
- 測試服：https://dinghantsai.github.io/tata-guide/test/ （資料與正式服分開）
- 原始碼 `src/index.html`，用 `tools/deploy.py` 部署（見 CLAUDE.md）

## 架構

| 層 | 放哪裡 | 內容 | 更新方式 |
|---|---|---|---|
| 遊戲資料 | 本 repo `docs/data/tata_db.json`（Pages 發佈） | 塔塔圖鑑、進化線、臭潮技能與數值、殭屍首領、晶片、社群陣容、系統知識 | 手動：收到遊戲更新消息時請 Claude 抓取（見下方） |
| 攻略資料 | 瀏覽器 localStorage；設定 Firebase 後同步到 Firestore | 學生、持有塔塔、指導清單、陣容、紀錄、注意事項庫 | 在工具裡編輯 |

## 工具功能（v0.1）

- **學生**：進度（主線、營火、首領星、臭潮、首領挑戰）、目標、道館進度（依持有塔塔自動估算解鎖條件）
- **持有塔塔**：登記型態、星級、等級、閃光、備註
- **指導清單**：從注意事項庫指派或新增專屬事項；優先度、狀態、期限、教練補充；學生可回報完成
- **陣容**：5×5／4×3 盤面編輯，可從社群陣容複製再改
- **紀錄**：每次指導的筆記時間軸
- **注意事項庫**：自訂分類、標籤、相關塔塔、適用時機；修改後自動同步到已指派的學生（除非改成專屬版本）
- **圖鑑**：260 種型態、70 條進化線、殭屍與首領剋制、臭潮晶片、系統知識
- **陣容參考**：主線、道館、首領挑戰的社群通關陣容
- **設定**：資料網址、匯入匯出備份、Firebase 同步、分類管理

## Firebase 設定（攻略資料同步）

專案：`tata-guide`（Firestore 位置 asia-east1 台灣、Google 登入、授權網域 dinghantsai.github.io、規則＝`firebase/firestore.rules`）

- 網站內建設定放在 `docs/firebase-config.json`（firebaseConfig 的 JSON），工具開啟時自動讀取，教練與學生打開網址直接按「用 Google 登入」即可
- 學生：在學生資料填他的 Google 帳號，學生登入同一個網址後會在「分享給我的攻略」看到自己的攻略，並可回報完成
- 規則有修改時，到 Firebase 主控台 Firestore → 規則 貼上並發布

## 遊戲資料更新（手動）

在 repo 根目錄：

```bash
python3 data/build_db.py        # 抓上游最新資料 → docs/data/tata_db.json、changes.md、changelog.md、縮圖
```

- 上游 1：[jeremycanlas/clash-of-critters-horde-planner](https://github.com/jeremycanlas/clash-of-critters-horde-planner)（MIT；資料來自 [Clash of Critters Wiki](https://clashofcritters.wiki.gg/)，CC BY-SA 4.0）
- 上游 2：[qaz6209031/clash-critters-formations](https://github.com/qaz6209031/clash-critters-formations)（官方 Discord 社群陣容整理）
- 台版中文名：`data/zh_names.txt`（取自 [stageguidehub.com](https://stageguidehub.com/zh-TW/)，站方註明部分譯名尚待核對）
- 人工知識：`data/curated.json`（元素、進化、餵食、道館、臭潮、強度榜等）

`changes.md` 會列出新增／移除／變動的塔塔與首領、缺中文名的項目；確認後提交推送即發佈。

## 版本紀錄

### v0.2.2（2026-12-11，測試服）
- 玩家概況：移除營火等級、首領星、臭潮最高波次、首領挑戰最高難度、塔塔等級；新增「玩家等級」（舊的塔塔等級自動帶入）
- 持有塔塔：移除星級；等級改為跟玩家等級連動（只顯示）

### v0.2.1（2026-12-11，測試服）
- 修正：在「待確認」篩選裡按「確認收錄」後，攻略看起來消失（其實已收錄、但篩選卡住）；現在會提示收錄到哪個分類、捲到該則並標亮
- 篩選列固定顯示「全部狀態／待確認／已收錄」

### v0.2.0（2026-12-11，測試服）
- 改成朋友小隊共用：玩家取代學生，大家都能編輯；可指定「負責規劃」的人
- 只有名單上的 Gmail 能登入，名單由管理員在設定頁維護
- 測試服／正式服分離（網址與資料都分開），部署腳本支援推正式、退版
- 攻略庫：每則可刪除、可多選刪除；預設攻略 26 則（含 10 則活動攻略）可隨時補回；「待確認」狀態與來源影片欄位
- 新增「影片待整理」清單，配合 Claude 批次整理影片成攻略
- v0.1 的學生資料自動轉成玩家

### v0.1.1（2026-12-11）
- 自動讀取網站內建的 Firebase 設定（docs/firebase-config.json），不用每台電腦各自貼設定
- 頁面上方加「用 Google 登入」按鈕
- 修正：在學生頁點左側選單「學生」會回到列表

### v0.1.0（2026-12-11）
- 第一版：學生、持有塔塔、指導清單、陣容、紀錄、注意事項庫（含 16 則範例）、圖鑑、陣容參考、設定
- 遊戲資料：塔塔 260、進化線 70、殭屍／首領 66、晶片 49、主線陣容 1433、道館陣容 122、首領挑戰陣容 16
