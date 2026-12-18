# tata-guide 作業說明（給 Claude）

使用者（管理員 dinghantsai@gmail.com）和 4～5 位朋友一起玩《塔塔冒險隊》，用這個工具共同規劃養成。回覆使用繁體中文。
工具不分教練／學生：大家共用玩家檔案、攻略庫、影片清單；只有 Firestore `config/access` 名單上的 Gmail 能登入。

## 版本與部署（測試服 → 正式服）

- 唯一原始碼：`src/index.html`（含 `__ENV__`、`__VERSION__` 佔位字），不要直接改 `docs/index.html` 或 `docs/test/index.html`。
- 每次調整：改 src → `python3 tools/deploy.py test <新版號>` → 截圖檢查 → commit/push → 給使用者測試服網址。
  - 測試服 https://tataraid.github.io/test/ ，資料存在 `test_` 開頭的集合，與正式服分開。
  - 版號：功能變動加第二碼（0.3.0），視覺／小修加第三碼（0.2.1）。
- 使用者說 OK 才推正式服：`python3 tools/deploy.py prod` → commit → `git tag prod-v<版號>` → push（含 tags）。正式服是測試服那一版原封不動換 ENV。
- 退版：`python3 tools/deploy.py rollback <版號>` → commit/push。`python3 tools/deploy.py status` 看目前版本。
- 本機截圖：在 docs/ 起 http server，開 `http://127.0.0.1:PORT/test/index.html?mock=1`（只有 localhost 會略過登入，用假帳號）。
- 單檔下載版：把 docs/test 或 docs 的 index.html 交給使用者即可（會從 GitHub Pages 讀資料與雲端設定）。
- README 版本紀錄要補上每個正式版。

## Firestore

- 規則檔 `firebase/firestore.rules`；修改後要到 Firebase 主控台 Firestore → 規則 貼上並發布（可用 Chrome：CodeMirror 6 用 `document.querySelector('.cm-content').cmView.view.dispatch(...)` 換內容）。
- 集合：`config/access`（members、names，只有管理員可寫）、`players`、`tips`、`videos`、`lineups`（陣容試排），測試服加 `test_` 前綴。

## 「塔塔有更新，幫我抓」

1. `python3 data/build_db.py`（上游 clone 到 repo 外 `../_upstream`；缺 Pillow 就 `pip install pillow --break-system-packages`）。
2. 讀 `docs/data/changes.md`：缺中文名 → 用 Chrome 開 https://stageguidehub.com/zh-TW/ ，抓 `/assets/main-*.js`，正規式 `([\w-]+):\{name:\`([^\`]+)\`` 取 `slug=中文名`，補進 `data/zh_names.txt`（別名在 `#aliases`：`slug~別名`），再建置一次。
3. 攻略知識類變動寫進 `data/curated.json`；進化試煉條件：wiki 各塔塔頁「Evolution Trial」英文原文存在 `data/wiki_trials_en.json`（用 Chrome 逐頁抓），`python3 data/trials_zh.py` 規則翻成 `data/evo_trials.json`（對不上的句子會印 UNMATCHED，要補規則），build_db 會放進 knowledge.evoTrials；賽季平衡調整在 `balanceS5`（buff/nerf/watch/notes，以進化線 T1 id 為鍵，圖鑑與持有塔塔會顯示 S5↑／S5↓，新賽季換成新的 key 並改 src 讀取處）；資料來源還沒收錄的新塔塔記在 `newTatari`；預設攻略在 `defaultTips`（每則有固定 `key`，工具用它判斷「補回預設攻略」）。
4. 摘要給使用者確認後再 commit/push。

## 「整理影片」

1. 用使用者的 Chrome 開工具（正式服或使用者指定的服），使用者已登入；用 javascript_tool 讀 `S.data.videos.filter(v=>v.status!=='done')`。
2. 逐支在新分頁開 YouTube。實測可行的取字幕方法（2026-12-11 驗證）：
   - 中文影片常只有「英文（自動產生）」字幕，內容其實是中文語音的英譯，可用；直接 fetch 字幕檔會回空（被擋），轉錄稿按鈕也常不存在。
   - 用 javascript_tool：在 `#movie_player` 掛 MutationObserver 收集 `.ytp-caption-segment` 文字與 `video.currentTime`，影片靜音、`playbackRate=4` 播放；`timeupdate` 時在結尾前 3 秒自動 pause（避免自動播下一支）。5 分鐘影片約 75 秒跑完。
   - 結束後去重（後一句以前一句開頭就丟掉前一句），寫進頁面上一個全螢幕 `<article>`，用 get_page_text 一次讀出。
   - 沒有任何字幕：seek 到各時間點截圖看畫面，並在摘要註明「無字幕，依畫面整理」。
   - 播放清單／頻道：先把影片網址全部加進清單。
3. 字幕是英譯時，把名詞轉回台版中文（塔塔用資料庫中文名，活動與道具名照遊戲內用語，不確定就在文末註明）；摘要用自己的話寫，結構：重點結論 → 細節條列 → 適用時機；標出時間點（例如 5:30）。
4. 在工具頁面內新增攻略：建立 `{id:uid(),title,body,category,priority,tags,refs,video,videoTitle,draft:true,createdAt:now(),createdBy:me(),_localOnly:true}` 推進 `S.data.tips` 後呼叫 `touch('tips',t)`；把影片 `status:'done'`、`tipIds:[...]` 後 `touch('videos',v)`；最後 `render()`。
5. 回報整理了哪些影片、各寫成哪幾則（都標「待確認」，由懂的玩家確認後收錄）。

## 「處理推薦請求」（AI 推薦養成順序）

1. 用使用者的 Chrome 開測試服（或指定的服），javascript_tool 讀 `S.data.players.filter(p=>p.aiReq&&p.aiReq.status==='pending')`，每位用 `aiPack(p)` 取得打包文字（持有、試煉、準備養成、餵食、陣容、玩家等級、主線進度，以及目標與補充說明）。使用者也可能直接把「複製打包資料」的文字貼進對話。
2. 依目標（綜合／主線／道館／奪金／臭潮／首領）推薦，參考：`knowledge` 的 tierList、balanceS5、evoTrials、陣容參考統計、已收錄攻略、陣容試排裡的社群陣容。區分玩法，不要把暫定當確定。
3. 寫回：`p.aiRecs.push({id:uid(),title,basis,source:'Claude ' + 日期,conf:'high'|'mid'|'low',createdAt:now(),createdBy:me(),items:[{fid:T1家族id,to:目標階,reason}]})`，`p.aiReq.status='done'`，`touch('players',p)`，`render()`。items 是物件陣列（Firestore 不能巢狀陣列）。
4. 回報每位寫了哪幾份推薦、主要依據與不確定處。

## 原則

- 不要把玩家資料寫進 repo；`tata_db.json` 的 `id` 是英文 slug，不要改名。
- 社群陣容是玩家自行回報，介面與報告都不要說成官方或已驗證。
- 遊戲名詞的台版譯名可能和攻略網站不同，以遊戲內為準。
