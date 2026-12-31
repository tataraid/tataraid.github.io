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

- 規則檔 `firebase/firestore.rules`（含 requests、prefs 的版本已於 2026-12-18 17:26 發布）；修改後要到 Firebase 主控台（網址 `/project/tata-guide/firestore/databases/-default-/security/rules`，發布後約 1～2 分鐘才生效） Firestore → 規則 貼上並發布（可用 Chrome：CodeMirror 6 用 `document.querySelector('.cm-content').cmView.view.dispatch(...)` 換內容）。
- `requests/{email}`＝加入申請（本人送出 pending，管理員在「設定 → 小隊名單」按同意後寫進 config/access 並建立或接上玩家卡；只有管理員能同意）；`prefs/{email}`＝個人主題與頁面背景（只有本人讀寫）。兩者測試服、正式服共用。申請人的暱稱與信箱是外部輸入：畫面一律 esc()，不要放進 onclick 字串（用 data-e）。
- 集合：`config/access`（members、names，只有管理員可寫）、`players`、`tips`、`videos`（含追蹤頻道 id='channels'）、`lineups`（陣容試排），測試服加 `test_` 前綴。

## 資料庫每週更新（「塔塔有更新，幫我抓」也是這個流程）

資料來源以 **TataDex（https://tatadex.org/zh-hant/）** 為主：中文技能、臭潮技能、食物、餵養、進化條件（含星數與核驗）、新塔塔。
塔塔**名字維持工具現有的台版譯名**（使用者 2026-12-18 決定）；tatadex 的國服譯名轉繁體後放進 zhAlias 當別名。
圖片、技能數值、射程、陣容參考仍來自上游 repo（tatadex 註明遊戲圖片不另授權，不從 tatadex 抓圖）。

1. 雲端工作區連不到 tatadex.org，用使用者的 Chrome：開 https://tatadex.org/zh-hant/tatari/ ，javascript_tool 貼上 `tools/tatadex_scrape.js` 全文執行（只抓公開頁，不碰 robots 禁止的 /api/；約 5 分鐘）。
2. 輪詢 `window._tdx.done`；完成後看 `window._tdx.chunks.length` 與 `window._tdx.errors`。每段：`window._tdxShow(i)` 後在同一個 browser_batch 連呼叫 get_page_text 三次（輸出夠大才會存成檔案，不會塞進對話）。
3. `python3 data/tatadex_import.py <各輸出檔>` → `python3 data/tatadex_parse.py` → `python3 data/build_db.py`（上游同時更新；缺套件：`pip install opencc-python-reimplemented pillow --break-system-packages`）。
4. 檢查 `docs/data/changes.md` 與 tata_db.json 的 `warnings`：`tatadexAdded`（新塔塔，沒有圖片）、`tatadexIdMismatch`（英文 slug 對不上的，例：rockwu／rockong 在 tatadex 對調，已改用中文名對）。新塔塔若有台版名，補進 `data/zh_names.txt`。
5. 賽季平衡（balanceS5）、強度榜（tierListTW 等）、攻略類知識仍在 `data/curated.json` 人工維護；tatadex 的強度榜頁也會抓下來（pages），有新的可參考。
6. 資料檔 `docs/data/tata_db.json` 測試服與正式服共用，commit/push 後兩邊都會更新；回報新增／變動的塔塔與進化條件。

## 「更新陣容資料」（主線／道館／首領挑戰，排程每次檢查都做，也可手動要求）

1. `git pull` 後執行 `python3 data/build_db.py`（上游 clone 到 `../_upstream`）。上游 formations 有新提交就會帶進新陣容；每組第一次出現的日期記在 `data/formation_dates.json`，近 60 天的寫進陣容的 `added` 欄。
2. 主線陣容：上游審核過的（selected_for_website）優先；審核過的沒涵蓋到的關卡，用上游還沒審核的玩家回報補上（有盤面、needs_review 不是 true），標 `unreviewed`，畫面顯示「未審核」。2026-12-21 第一次補進 453 組時把日期設成空白，避免最新消息洗版。
   看輸出的「新增陣容」。工具會自動在側欄標「新 N」（7 天內）、在「最新消息」列出「主線陣容更新：新增 N 組」（21 天內），不用另外寫攻略。
3. 檢查：三類陣容總數沒有大減（任一類比上一版少 10% 以上就不要推，回報使用者）、沒有「缺中文名稱」警告（有就回報，資料照推）、`tata_db.json` 能正常解析。
4. 有新增或變動才 commit＋push，只加 `data/formation_dates.json`、`docs/data/`、`docs/img/`；沒有變動就 `git checkout docs/data` 還原，不要留空的紀錄。這一步不改 src、不部署版本、不推正式服。

### 道館陣容多來源（v0.15，使用者 2026-12-31 要求每關都要有得選）

- 上游只收每關 1 組；其他來源放在 `data/dojo_raw/`，`python3 data/dojo_import.py` 產生 `data/dojo_extra.json`，再跑 `build_db.py` 併入（同站位只補來源）。
- stageguidehub（robots 全開，彙整 TataDex、Discord、Reddit、韓國 뚜까이드、日文 wiki）：Chrome 內逐頁 fetch `/en/dojo/<water|fire|grass|rock|lightning>/<階>/<關>`，每次間隔 0.15 秒，取 `article` 的 `h2／p／li「(列, 欄) 英文名 · T階」／a`，存成 `w2-9|說明|11Name:2,…|來源標籤|網址`。
- tatacalc（robots 全開）：`/zh-tw/gym/<water|fire|grass|rock|electric>/`，`article#gym-level-階-關` 裡的 `ol li[value]`，value 1～12＝由左到右、由上到下。
- TataDex 道館總頁只有對手隊伍，玩家陣容走 `/api/`（robots 禁止，不要抓）。
- TapTap（使用者指定）：搜尋「塔塔冒险队 道馆」，貼文是截圖，要看圖謄寫進 `taptap_boards.py`。**截圖多半是過關後拍的，畫面標的是下一關**（標題 2-9、畫面寫 2-10），以標題為準；階數看腳下的羅馬數字，不要看外型（玩家可以換外觀）。看不清楚的不要收。
- 盤面 4×3，最上面是前排；每組必須剛好 5 隻、同屬性、不同家族，否則不收。畫面用字：玩家分享、已回報過關（作者說打過），不要說成實測。

## 「整理影片」

1. 用使用者的 Chrome 開工具（測試服或使用者指定的服），使用者已登入；用 javascript_tool 讀 `vids().filter(v=>vStage(v)==='todo')`。
2. 逐支在新分頁開影片取字幕。
   - **全程靜音**：使用者不想聽到影片聲音。（2026-12-29 實測：`mute()` 換頁後會失效，YouTube 會自動播放出聲。每次載入後要反覆 `mute()`＋`setVolume(0)`＋`pauseVideo()`，並用 `isMuted()` 確認；只看畫面時保持暫停，用 `currentTime`／`seekTo` 跳時間點。換影片優先在同一頁用 `cueVideoById`，少換頁。結束時恢復原音量。）開始前在 YouTube 分頁執行播放器 `mute()`（會記住設定，之後換頁也靜音），每支影片載入後立刻 `video.muted=true` 並在取完字幕後 `pause()`；全部讀完再 `unMute()` 恢復，並清掉暫存。
   - YouTube（2026-12-18 驗證，不用播放）：直接 fetch 字幕檔會回空，要攔截播放器自己的請求。影片頁載入 3 秒後，攔截 `XMLHttpRequest`／`fetch` 中網址含 `timedtext` 的回應，再對播放器 `unloadModule('captions')`→`loadModule('captions')`→`setOption('captions','track', 中文優先的軌)`，約 1～3 秒就拿到 json3（`events[].segs[].utf8`、`tStartMs`）。一般影片的播放器是 `#movie_player`；Shorts 網址會轉到 `/shorts/`，播放器是 `#shorts-player`，方法一樣。多支影片時把結果存在 youtube.com 的 localStorage，最後一次寫進 `<article>` 用 get_page_text 讀出，讀完刪掉。
   - 舊方法（備用）：MutationObserver 收 `.ytp-caption-segment`、`playbackRate=4` 播放，會漏句子。
   - B 站（2026-12-18 驗證）：`window.__INITIAL_STATE__.videoData` 取 bvid、cid → fetch `https://api.bilibili.com/x/player/wbi/v2?bvid=..&cid=..`（credentials:'include'）→ `subtitle.subtitles[0].subtitle_url`（補 https:）→ `body[].from/content`。b23.tv 短網址會轉址。
   - 沒有任何字幕：seek 到各時間點截圖看畫面（canvas drawImage 影片畫格可放大），註明「無字幕，依畫面整理」。
3. 字幕是英譯或簡中時，名詞轉回台版中文（塔塔用資料庫中文名，活動與道具照遊戲內用語，不確定就在文末註明）；用自己的話寫，結構：重點結論 → 細節條列 → 適用時機；標時間點（例如 5:30）。
4. 整理結果寫在影片上：`v.notes=[{id:uid(),title,body,category,priority:'高'|'中'|'低',tags,refs,createdBy:me()}]`，`v.status='review'`，`touch('videos',v)`，`render()`。**v0.12 起會直接出現在「最新消息」，沒有「待過濾」這一關**（使用者 2026-12-29 決定），報告裡不要再提醒使用者去過濾；不要自己另外寫進 tips。有用的消息由大家按「有用」（`likes:[信箱]`，存在 tips 或 v.notes 上），收在「有用」分頁。
5. **影片有推薦陣容而且看得到站位，就直接新增到陣容試排**（使用者 2026-12-29 要求），不用先問。一定要看影片畫面核對每一格，不能只靠字幕；站位不完整就不要建，在消息裡寫「站位請看影片 mm:ss」。
   - 格式：`{id:uid(),title,mode:'main'|'boss'|'dojo'|'gold'|'horde',side:'進攻'（奪金）,player:'',cells,note,video:影片網址,videoTitle,createdAt:now(),createdBy:me(),_localOnly:true}` → `S.data.lineups.push(l)`、`touch('lineups',l)`。`cells` 是一維陣列（列優先，最上面是前排；main／boss／gold 5×5、dojo 4×3、horde 6×6），每格放型態 id；horde 右邊玩家的塔塔寫成 `id|P2`，左隊放左 3 欄、右隊放右 3 欄。
   - 階數照影片畫面；圖鑑沒有的塔塔那格留空並寫在說明。說明寫：重點、替代、時間點、「社群玩家分享，非官方」。
   - `video` 要填，最新消息那則會自動出現「看站位」按鈕（用影片編號比對）。已有同一支影片的陣容就不要重複建。
6. 回報整理了哪些影片、各寫成哪幾則。

## 「更新追蹤頻道」（排程平日 8:00、週六日 23:00，也可手動要求）

1. 頻道清單在工具裡：`chDoc().list`（videos 集合中 id='channels' 那筆），每個 `{url,name,platform,any,kw,since,lastSeen}`。使用者在「影片待整理 → 追蹤頻道」增刪。
2. 讀最新影片（用 Chrome，同一個新分頁）：
   - YouTube：開 `https://www.youtube.com/@handle/videos` 取 `meta[itemprop=identifier]` 得 channel_id，在 youtube.com 頁面內 `fetch('/feeds/videos.xml?channel_id=..')`，用正規式取 `<yt:videoId>`、`<title>`、`<published>`（DOMParser 會被 TrustedHTML 擋；WebFetch 被 robots 擋）。
   - B 站：開 `https://space.bilibili.com/<mid>/upload/video`，等 3～4 秒，讀 `.upload-video-card`（`a[href*="/video/BV"]` 取 BV 號、`.bili-video-card__title` 取標題、副標含「x小時前／x天前／12月14日」）。
   - 巴哈（`platform:'bahamut'`，https://forum.gamer.com.tw/B.php?bsn=85848 ）：在 forum.gamer.com.tw 頁面內 `fetch('/B.php?page=1&bsn=85848')`（新文不多，看 1～2 頁），`.b-list__row` 取 `.b-list__main__title`、`a[href*=snA=]`、`.b-list__summary__sort`；snA 比 `lastSn` 大的才是新文。內文 `fetch('/C.php?bsn=85848&snA=N')` 讀第一篇 `.c-article__content`，每次間隔約 1 秒。只收攻略、心得整理、機制說明、版本整理；問題、徵友、換卡、曬圖、閒聊、個人感想不收。只有截圖的單章主線站位文不要一篇一則，加進「巴哈主線站位文索引」那則的對應章節。
     寫成 `{id:uid(),url:'https://forum.gamer.com.tw/C.php?bsn=85848&snA=N',title,channel:'巴哈・作者',publishedAt:'YYYY-MM-DD',auto:true,status:'review',createdAt:now(),createdBy:me(),_localOnly:true,notes:[...]}`，用自己的話摘要、不要照抄原文；更新該筆的 `lastSn`、`lastSeen`。
3. 只看發布日期 ≥ 該頻道 `since` 的影片；已在 `vids()` 裡的（比對 YouTube 影片 id 或 BV 號，網址格式可能不同）跳過。
4. 篩選：有 `kw` 的頻道一律看 `kw`（就算 `any` 是 true；用「／」分開，不分大小寫，符合一個就收；英文頻道 Clash of Critters、日文頻道 モンサバ／モンスターサバイバル），沒有 `kw` 且 `any` 不是 true 的，標題要含「塔塔冒險隊」或「塔塔冒险队」；直播回放、周邊、抽獎不收；英文、日文影片一樣整理成台版中文；有賽季（S5、S6…）、奪金/夺金、人機/人机 一定收；其他由 Claude 判斷是否為攻略（養成、陣容、活動、試煉、強度、平衡、通關…都算；劇情短劇、抽卡開箱、純娛樂不收）。寧可多收。
5. 收進來的加成影片：`{id:uid(),url,title,channel:name,publishedAt,auto:true,status:'todo',createdAt:now(),createdBy:me(),_localOnly:true}` → `touch('videos',v)`；更新頻道 `lastSeen`（最新看到的影片日期）與 `chDoc().lastRun=now()`，`touch('videos',chDoc())`。
6. 接著照「整理影片」把待整理的都整理好（`status='review'`＝已整理）。回報新增哪些、跳過哪些（附原因）。

## 「處理推薦請求」（AI 推薦養成順序）

1. 用使用者的 Chrome 開測試服（或指定的服），javascript_tool 讀 `S.data.players.filter(p=>p.aiReq&&p.aiReq.status==='pending')`，每位用 `aiPack(p)` 取得打包文字（持有、養成順序、餵食、玩家等級、主線進度，以及目標與補充說明）。使用者也可能直接把「複製打包資料」的文字貼進對話。
2. 依目標（綜合／主線／道館／奪金／臭潮／首領）推薦，參考：`knowledge` 的 tierList、balanceS5、evoTrials、陣容參考統計、已收錄攻略、陣容試排裡的社群陣容。區分玩法，不要把暫定當確定。
3. 寫回：`p.aiRecs.push({id:uid(),title,basis,source:'Claude ' + 日期,conf:'high'|'mid'|'low',createdAt:now(),createdBy:me(),items:[{fid:T1家族id,to:目標階,reason}]})`，`p.aiReq.status='done'`，`touch('players',p)`，`render()`。items 是物件陣列（Firestore 不能巢狀陣列）。
4. 回報每位寫了哪幾份推薦、主要依據與不確定處。
5. 推薦區依 createdAt 倒序（新的在最上面，使用者 2026-12-25 要求）。同主題有新推薦時新增一份，不要覆蓋舊的，舊標題前加「（舊）」；刪除由使用者決定。

## 介面（v0.10 起）

- 左側分四組：小隊（玩家）、影片（最新消息、陣容試排、影片待整理）、攻略（主線陣容、道館陣容、首領挑戰）、資料（圖鑑）（使用者 2026-12-25、12-29 調整）。
- 最新消息、影片待整理是左右兩欄：桌機版高度鎖在視窗內（`fitMdg`），左右各自在框內捲動，重新整理畫面時保留左欄捲動位置；手機版維持單欄。
- 最新消息依發布日期新到舊；預設攻略（`defaultKey`）固定排最後、日期欄顯示「預設」（使用者 2026-12-29 同意）。整理影片時一定要填 `publishedAt`（影片實際發布日），使用者自己貼的影片也要補。
- 首頁＝登入者自己的玩家頁（`p.member===me()`，v0.13，使用者 2026-12-29 要求），直接全部展開；其他人收在標題列「其他玩家」裡，預設收起。沒有對應玩家卡的人看到全部小卡。
- 總覽一頁由上到下：持有塔塔（T4／T3／T2／T1 各一排，可篩最愛與各屬性）→ 養成順序 → 活動規劃 → AI 推薦 → 優先餵食（使用者說先暫時留著）。
- 持有塔塔拖到別階那一排＝直接改成那一階（`setTier`，v0.13.1）；往上升會移出養成順序，提示上可按復原。
- **很多人用手機看，手機版要一樣好用**（使用者 2026-12-29 要求）：每次改畫面都要用 390×844、觸控模式檢查。手機不能靠拖曳或滑過才出現的按鈕（都要有點按的做法）；按鈕高度至少 36～44px；輸入框字級 16px 以上；長的橫列用左右滑動；不可以有整頁左右捲動。
- 「試煉中」已移除，只留養成順序：舊的 `p.trial` 由 `rst()` 併到 `p.queue` 最前面。「塔塔陣容」已移除，`p.teams` 舊資料保留但不顯示。不要再加回來。
- 陣容試排可按讚（`likes:[信箱]`），有人按讚的收在「有用」分頁；按讚不算編輯，用 `ord` 保住原本的日期與排序。
- 顏色一律用 `:root` 變數（淺色與 `data-theme=dark` 黑金各一組），不要寫死色碼；黑金取自 ark_raid 的 arkgold。
- 陣容參考不比對玩家持有（使用者決定：同一隻就能用，沒過是練度問題）。

## 活動規劃（v0.11 起）

- 活動日曆全隊共用，存在 videos 集合 id='calendar'（kind='calendar'：cur 目前活動、end 結束日、days 每場天數），不用改 Firestore 規則；`vids()` 會排除所有有 kind 的設定文件。沒有這筆時用 `EV_DEF`（2026-12-26 使用者截圖：神奇農場到 12/28）。
- 輪換順序 `ROT`：農場→釣魚→尋寶→漂流→遺蹟→圍獵，每場 3 天。農場、釣魚、尋寶、圍獵的先後有遊戲截圖；漂流、遺蹟的位置依 TataDex。
- 任務文字由 `evOfTask()` 對應活動；舊文字「限時活動使用活動道具」就是漂流大賽（2026-12-28 遊戲截圖確認，道具叫漂流艇），TataDex 也已改寫。
- 「A 或 B」型任務：TataDex 寫「合計達到 N（可混合累計）」，遊戲只寫「參加 A 或 B」和各自單獨的數量。`build_db.py` 的 `either_task()` 每次建置都改成遊戲寫法並註明「能否混合累計待確認」；確認後改這個函式。
- 星數存在玩家的 `p.stars[fid]`（總星數），畫面輸入的是「還差幾星」（跟遊戲顯示一樣）。沒填就是未知，不要當成夠。
- 排序：星數夠 → 未填 → 差 3 星內 → 差更多，同級依最新一份 aiRecs 的順序。處理推薦請求時也要看 `p.stars` 與活動日曆。
- 未放進「試煉中」的塔塔進度會不會累計，遊戲內尚未確認。巴哈玩家（snA=138、292，2026-09～10）說：選定試煉後約 1 天不能換；進度可跨兩期活動累積，但中途換塔塔會歸零。

## 原則

- 不要把玩家資料寫進 repo；`tata_db.json` 的 `id` 是英文 slug，不要改名。
- 社群陣容是玩家自行回報，介面與報告都不要說成官方或已驗證。
- 遊戲名詞的台版譯名可能和攻略網站不同，以遊戲內為準。
