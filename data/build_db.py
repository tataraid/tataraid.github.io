#!/usr/bin/env python3
"""塔塔冒險隊攻略資料庫建置程式。

用法：
  python3 data/build_db.py            （在 repo 根目錄執行；預設上游放 ../_upstream，輸出到 docs/）

步驟：
  1. 更新（或下載）兩個上游開源 repo 到 SRC_DIR
       - jeremycanlas/clash-of-critters-horde-planner（MIT，資料來自 clashofcritters.wiki.gg）
       - qaz6209031/clash-critters-formations（社群陣容：主線／道館／首領挑戰）
  2. 合併 raw/zh_names.txt（台版中文名稱）與 curated.json（人工維護知識）
  3. 輸出 docs/data/tata_db.json，與上一版比對後寫 docs/data/changes.md，並把報告附加到 docs/data/changelog.md
  4. 產生塔塔與殭屍縮圖 docs/img/t、docs/img/z（64px webp）
"""
import hashlib
import argparse, json, os, re, subprocess, sys, datetime, glob, collections

HERE = os.path.dirname(os.path.abspath(__file__))
REPOS = {
    "planner": "https://github.com/jeremycanlas/clash-of-critters-horde-planner.git",
    "formations": "https://github.com/qaz6209031/clash-critters-formations.git",
}
# 首領挑戰改名（Bloxodes 整理）：chapter slug -> (挑戰模式 slug, 英文名)
BOSS_CHALLENGE = {"manager-zobo": ["dean-zobo", "Dean Zobo"], "popstar-zobo": ["pop-star", "Pop Star"],
                  "goonch-zobo": ["frankenfish", "Frankenfish"], "roadhog-zobo": ["road-bully", "Road Bully"],
                  "tipsy-zobo": ["tipsy-zobo", "Tipsy Zobo (enhanced)"]}
DIRNAME = {"planner": "clash-of-critters-horde-planner", "formations": "clash-critters-formations"}


def sh(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def sync_repo(src, key):
    path = os.path.join(src, DIRNAME[key])
    if os.path.isdir(os.path.join(path, ".git")):
        sh("git", "fetch", "--depth", "1", "origin", cwd=path)
        sh("git", "reset", "--hard", "FETCH_HEAD", cwd=path)
    else:
        os.makedirs(src, exist_ok=True)
        sh("git", "clone", "--depth", "1", REPOS[key], path)
    commit = sh("git", "log", "-1", "--format=%H|%cI", cwd=path).split("|")
    return path, {"repo": REPOS[key], "commit": commit[0], "committed": commit[1]}


def load_zh():
    names, aliases, zobo = {}, {}, {}
    section = "names"
    with open(os.path.join(HERE, "zh_names.txt"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                section = line[1:]
                continue
            if section == "names":
                k, v = line.split("=", 1); names[k] = v
            else:
                k, v = line.split("~", 1)
                (aliases if section == "aliases" else zobo)[k] = v
    return names, aliases, zobo


def read_formations(forms):
    """讀上游 formations repo，回傳 (主線, 道館, 首領) 三個清單。"""
    campaign = []
    for f in sorted(glob.glob(os.path.join(forms, "**", "stage-*", "reviewed-formations.json"), recursive=True),
                    key=lambda p: int(p.split("stage-")[1].split(os.sep)[0])):
        ch = int(f.split("stage-")[1].split(os.sep)[0])
        rows = json.load(open(f, encoding="utf-8"))
        covered = set()
        for r in rows:
            if not r.get("selected_for_website"):
                continue
            stages = r.get("website_stage_numbers") or list(range(r["stage_start"], r["stage_end"] + 1))
            covered |= set(stages)
            campaign.append({"ch": ch, "stages": [min(stages), max(stages)], "lv": r.get("tatari_level"),
                             "board": r["board"], "alt": bool(r.get("alternative")),
                             "src": r.get("source_message_url") or r.get("source_message_id")})
        # 上游還沒審核的玩家回報：只補「審核過的陣容沒有涵蓋到」的關卡，標 unreviewed
        for r in rows:
            if r.get("selected_for_website") or not r.get("board") or r.get("needs_review"):
                continue
            stages = [x for x in range(r["stage_start"], r["stage_end"] + 1) if x not in covered]
            if not stages or not any(c for row in r["board"] for c in row):
                continue
            covered |= set(stages)
            campaign.append({"ch": ch, "stages": [min(stages), max(stages)], "lv": r.get("tatari_level"),
                             "board": r["board"], "alt": False, "unreviewed": True,
                             "src": r.get("source_message_url") or r.get("source_message_id")})
    dojo = []
    for r in json.load(open(os.path.join(forms, "dojo", "reviewed-dojo-formations.json"), encoding="utf-8")):
        if not r.get("selected_for_website"):
            continue
        s = r.get("website_stage_numbers") or []
        dojo.append({"element": r["element"], "floor": r["floor"], "stages": [min(s), max(s)] if s else None,
                     "board": r["board"], "alt": bool(r.get("alternative")), "by": r.get("display_name"),
                     "posted": r.get("posted_at"), "src": r.get("source_message_url")})
    merge_dojo_extra(dojo)
    boss = []
    for r in json.load(open(os.path.join(forms, "boss", "reviewed-boss-formations.json"), encoding="utf-8")):
        if not r.get("selected_for_website", True):
            continue
        boss.append({"boss": r.get("boss"), "mode": r.get("mode"), "difficulty": r.get("difficulty"),
                     "endlessDamage": r.get("endless_damage"), "lv": r.get("tatari_level"),
                     "board": r["board"], "by": r.get("display_name"), "posted": r.get("posted_at"),
                     "src": r.get("source_message_url")})
    campaign.sort(key=lambda f: (f["ch"], f["stages"][0], f.get("alt", False)))
    return campaign, dojo, boss


def merge_dojo_extra(dojo):
    """併入 data/dojo_extra.json（data/dojo_import.py 產生）。站位一樣就只補來源，不重複列。"""
    path = os.path.join(HERE, "dojo_extra.json")
    if not os.path.exists(path):
        return
    base = {}
    for f in dojo:
        base.setdefault((f["element"], f["floor"], json.dumps(f["board"])), []).append(f)
        f["srcs"] = [{k: v for k, v in (("site", "Discord"), ("by", f.get("by")), ("url", f.get("src"))) if v}]
    for x in json.load(open(path, encoding="utf-8")):
        same = [f for f in base.get((x["element"], x["floor"], json.dumps(x["board"])), []) if f["stages"] and f["stages"][0] <= x["stages"][0] and x["stages"][1] <= f["stages"][1]]
        if same:
            have = {s.get("url") for s in same[0]["srcs"]}
            same[0]["srcs"] += [s for s in x["srcs"] if s.get("url") not in have][:5]
            continue
        dojo.append(dict(x, alt=False, extra=True, src=x["srcs"][0].get("url")))


def fkey(kind, f):
    """一組陣容的識別碼：用來判斷是不是新出現的。"""
    if kind == "main":
        return f"main|{f['ch']}|{f['src']}|{f['stages'][0]}"
    if kind == "dojo":
        if f.get("extra"):
            return "dojo+|%s|%s|%s" % (f["element"], f["floor"], hashlib.md5((json.dumps(f["board"]) + str(f["stages"])).encode()).hexdigest()[:12])
        return f"dojo|{f['element']}|{f['floor']}|{f['src']}|{(f['stages'] or [0])[0]}"
    return f"boss|{f['boss']}|{f['mode']}|{f['difficulty']}|{f['src']}"


def stamp_added(campaign, dojo, boss, committed):
    """把每組陣容第一次出現的日期記在 data/formation_dates.json，近 60 天內的寫進 added 欄（工具用來標「新」與列進最新消息）。"""
    path = os.path.join(HERE, "formation_dates.json")
    log = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    today = committed[:10]
    first = not log
    extra_seen = any(k.startswith("dojo+") for k in log)
    cut = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
    new = collections.Counter()
    for kind, lst in (("main", campaign), ("dojo", dojo), ("boss", boss)):
        for f in lst:
            k = fkey(kind, f)
            if k not in log:
                quiet = first or (f.get("extra") and not extra_seen)   # 第一次匯入的額外道館陣容不標日期，避免洗版
                log[k] = "" if quiet else today
                if not quiet:
                    new[kind] += 1
            if log[k] and log[k] >= cut:
                f["added"] = log[k]
    json.dump(dict(sorted(log.items())), open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return {} if first else dict(new)

# tatadex 把「參加 A 或 B」寫成「A＋B÷換算，合計達到 N（可混合累計）」。遊戲內（台版截圖 2026-12-28，海兔淑女）寫的是
# 「參加漂流大賽或釣魚大賽」，並分別列出單獨做的數量；能不能混合累計沒有寫，所以改成跟遊戲一致並註明待確認。
EITHER = [("漂流大賽", "使用漂流艇"), ("釣魚大賽", "消耗魚竿"), ("圍獵臭臭", "消耗金獵幣"), ("神奇農場", "使用肥料"),
          ("營地尋寶", "挖開寶藏地塊"), ("遺蹟探險", "消耗火把")]
def either_task(x):
    """回傳改寫後的任務；不是「可混合累計」就原樣回傳，認不得的格式印出警告。"""
    if "可混合累計" not in x:
        return x
    y = re.sub(r"\s", "", x)
    m = re.search(r"合計達到(\d+)", y)
    parts = re.split(r"[＋+]", re.split(r"，合計達到|≥", y)[0])
    out = []
    for q in parts:
        ev = next((e for e in EITHER if q.startswith(e[0])), None)
        d = re.search(r"÷(\d+)$", q)
        n = int(m.group(1)) * (int(d.group(1)) if d else 1) if m else int(d.group(1)) if d and "≥1（" in y else None
        if not ev or not n:
            print("警告：看不懂的混合累計任務，保留原文：", x)
            return x
        out.append((ev[0], "%s %s" % (ev[1], format(n, ","))))
    return "參加%s：%s（能否混合累計待確認）" % ("或".join(o[0] for o in out), "，或".join(o[1] for o in out))


def apply_tatadex(db, prev_trials):
    """用 data/tatadex.json（tatadex.org 整理）補齊／覆蓋：中文技能、臭潮技能、食物、餵養、進化條件、新塔塔。
    名字維持台版譯名（zh），tatadex 的國服譯名放進 zhAlias。"""
    path = os.path.join(HERE, "tatadex.json")
    if not os.path.exists(path):
        return prev_trials, []
    tdx = json.load(open(path, encoding="utf-8"))
    zh_tw = load_zh()[0]                    # 台版譯名（data/zh_names.txt）優先
    T, E = tdx["tatari"], tdx.get("evolutions", {})
    fix = lambda s: s.replace("巖", "岩").replace("慄", "栗") if isinstance(s, str) else s
    same = {"sizribb": "sizzribb"}          # tatadex 拼法不同
    byid = {t["id"]: t for t in db["tatari"]}
    # 新塔塔（我們的資料來源還沒有的）
    added = []
    zh2slug = {}
    for slug, d in T.items():
        zh2slug.setdefault(fix(d.get("zhCN") or ""), slug)
    # tatadex 沒有英文 slug 的（pet-xx-x）用中文名或「同進化線＋同階」對回我們的 id
    name2id = {}
    for t in db["tatari"]:
        for n in [t.get("zh")] + (t.get("zhAlias") or "").split("、"):
            if n:
                name2id.setdefault(n, t["id"])
    for slug, d in T.items():
        if slug in byid or slug in same:
            continue
        hit = name2id.get(fix(d.get("zhCN") or ""))
        if not hit:
            fam_hit = next((byid[name2id[fix(n)]]["family"] for n in d.get("chainCN", []) if fix(n) in name2id), None)
            if fam_hit and d.get("tier"):
                hit = next((t["id"] for t in db["tatari"] if t["family"] == fam_hit and t["tier"] == d["tier"]), None)
        if hit:
            same[slug] = hit
    for slug, d in T.items():
        sid = same.get(slug, slug)
        if sid in byid or not d.get("element"):
            continue
        chain = [same.get(zh2slug.get(fix(n)), zh2slug.get(fix(n))) for n in d.get("chainCN", [])]
        fam = chain[0] if chain and chain[0] else sid
        tw = zh_tw.get(sid)
        rec = {"id": sid, "zh": tw or fix(d.get("zhCN")), "zhAlias": fix(d.get("zhCN")) if tw and tw != fix(d.get("zhCN")) else None, "en": d.get("en") or "", "element": d["element"],
               "role": d.get("role"), "tier": d.get("tier") or (chain.index(sid) + 1 if sid in chain else 1),
               "rarity": d.get("rarity") or "Rare", "color": None, "family": fam, "line": [c for c in chain if c],
               "skill": {"name": "", "text": ""}, "skillTypes": [], "description": None, "wiki": None, "fromTatadex": True}
        db["tatari"].append(rec); byid[sid] = rec; added.append(sid)
    fams = {f["id"]: f for f in db["families"]}
    for sid in added:
        r = byid[sid]
        f = fams.get(r["family"])
        if not f:
            f = {"id": r["family"], "zh": byid.get(r["family"], r)["zh"], "en": byid.get(r["family"], r)["en"], "element": r["element"],
                 "rarity": r["rarity"], "maxTier": 0, "forms": [], "hordeSkills": {}, "fromTatadex": True}
            fams[f["id"]] = f; db["families"].append(f)
        if sid not in f["forms"]:
            f["forms"].append(sid)
    for f in db["families"]:
        if f.get("fromTatadex"):
            f["forms"].sort(key=lambda x: byid[x]["tier"]); f["maxTier"] = max(byid[x]["tier"] for x in f["forms"])
            for x in f["forms"]:
                byid[x]["line"] = f["forms"]
    def alt_of(r, d):
        """英文 slug 對到不同階時：先用中文名，對不到（tatadex 改譯名）就用同進化線＋同階。"""
        alt = name2id.get(fix(d.get("zhCN") or ""))
        if alt:
            return alt
        return next((t["id"] for t in db["tatari"] if t["family"] == r["family"] and t["tier"] == d["tier"]), None)

    # 合併欄位
    mismatch = []
    cn2tw = {}                              # tatadex 國服譯名 → 台版譯名（進化條件文字裡的塔塔名用）
    for slug, d in T.items():
        r = byid.get(same.get(slug, slug))
        if r and d.get("tier") and r["tier"] != d["tier"]:
            # 英文 slug 對應不同（例：rockwu／rockong），改用中文名對
            alt = alt_of(r, d)
            mismatch.append("%s（tatadex T%s %s）→ %s" % (slug, d["tier"], fix(d.get("zhCN")), alt))
            r = byid.get(alt) if alt and byid.get(alt, {}).get("tier") == d["tier"] else None
        if not r:
            continue
        zcn = fix(d.get("zhCN"))
        if zcn and r.get("zh") and zcn != r["zh"]:
            cn2tw[zcn] = r["zh"]
        if zcn and zcn != r.get("zh"):
            al = [a for a in (r.get("zhAlias") or "").split("、") if a]
            if zcn not in al:
                al.append(zcn)
            r["zhAlias"] = "、".join(al)
        if d.get("skill"):
            r["skillZh"] = {k: fix(v) if isinstance(v, str) else [{"name": fix(e["name"]), "text": fix(e["text"])} for e in v] for k, v in d["skill"].items()}
        if d.get("desc"):
            r["descZh"] = fix(d["desc"])
        if d.get("foods"):
            r["foods"] = [fix(x) for x in d["foods"]]
        if d.get("feeding"):
            r["feeding"] = d["feeding"]
        r["tdx"] = {"verified": d.get("verified"), "checked": d.get("checked"), "url": "https://tatadex.org/zh-hant/tatari/%s/" % slug}
        f = fams.get(r["family"])
        if f and d.get("horde") and not f.get("hordeSkillsZh"):
            f["hordeSkillsZh"] = {lv: {"name": fix(v["name"]), "text": fix(v["text"]), "effects": [{"name": fix(e["name"]), "text": fix(e["text"])} for e in v.get("effects", [])]} for lv, v in d["horde"].items()}
    # 進化條件：tatadex 進化線頁（有星數與核驗）> tatadex 塔塔頁「下一階段進化條件」> 舊資料
    names = sorted(cn2tw, key=len, reverse=True)
    def tw_task(x):
        x = fix(x)
        for i, n in enumerate(names):          # 先換成佔位字，避免台版名又被較短的國服名誤換
            x = x.replace(n, "\0%d\0" % i)
        for i, n in enumerate(names):
            x = x.replace("\0%d\0" % i, cn2tw[n])
        return either_task(x)
    trials = dict(prev_trials)
    for fid, ev in E.items():
        f = fams.get(fid)
        if not f:
            continue
        for st in ev.get("steps", []):
            a, b = st["from"] - 1, st["to"] - 1
            if b >= len(f["forms"]):
                continue
            cur = f["forms"][a]
            trials[cur] = {"to": f["forms"][b], "unlock": ("%d 星" % st["stars"]) if st.get("stars") else (prev_trials.get(cur, {}).get("unlock") or ""),
                           "tasks": [tw_task(x) for x in st["tasks"]], "verified": st.get("verified"), "source": "tatadex 進化線（核驗 %s）" % ev.get("checked", "")}
    for slug, d in T.items():
        r = byid.get(same.get(slug, slug))
        if r and d.get("tier") and r["tier"] != d["tier"]:
            alt = alt_of(r, d)
            r = byid.get(alt) if alt and byid.get(alt, {}).get("tier") == d["tier"] else None
        if not r or r["id"] in trials and trials[r["id"]].get("source", "").startswith("tatadex 進化線"):
            continue
        line = r.get("line") or []
        if d.get("nextTrial") and r["id"] in line and line.index(r["id"]) + 1 < len(line):
            trials[r["id"]] = {"to": line[line.index(r["id"]) + 1], "unlock": prev_trials.get(r["id"], {}).get("unlock") or "",
                               "tasks": [tw_task(x) for x in d["nextTrial"]], "verified": d.get("verified"), "source": "tatadex 塔塔頁"}
    db["sources"]["tatadex"] = {"url": tdx["source"], "fetchedAt": tdx.get("fetchedAt"),
                                "note": "中文技能、臭潮技能、食物、餵養、進化條件、新塔塔取自 tatadex（其資料引用 wiki.gg／Fandom CC BY-SA 與遊戲客戶端）；塔塔名字維持台版譯名"}
    db["warnings"]["tatadexIdMismatch"] = mismatch
    return trials, added


def build(src, out, prev_path):
    planner, p_meta = sync_repo(src, "planner")
    forms, f_meta = sync_repo(src, "formations")
    cur = json.load(open(os.path.join(HERE, "curated.json"), encoding="utf-8"))
    zh, alias, zobo_zh = load_zh()
    pd = lambda n: json.load(open(os.path.join(planner, "data", n), encoding="utf-8"))

    tatari_raw = pd("tatari.json")
    skill_nums = pd("skill-numbers.json")
    horde_nums = pd("horde-numbers.json")
    ranges = pd("ranges.json")
    tier_colors = cur["rarity"]["tierColors"]

    tatari, missing_zh = [], []
    for t in tatari_raw:
        slug = t["slug"]
        if slug not in zh:
            missing_zh.append(slug)
        sk_name, _, sk_text = (t.get("skill") or "").partition(": ")
        rec = {
            "id": slug,
            "zh": zh.get(slug),
            "zhAlias": alias.get(slug),
            "en": t["name"],
            "element": t["type"],
            "role": t["role"],
            "tier": t["tier"],
            "rarity": t["rarity"],
            "color": "藍" if t["rarity"] == "Common" else tier_colors.get(str(t["tier"])),
            "family": t["family"].lower(),
            "line": [x.lower() for x in t["evolutionLine"]],
            "skill": {"name": sk_name, "text": sk_text},
            "skillTypes": t.get("skillTypes") or [],
            "description": t.get("description"),
            "wiki": t.get("wikiUrl"),
        }
        if slug in skill_nums:
            rec["skillNumbers"] = skill_nums[slug]
        if slug in ranges.get("bySlug", {}):
            rec["range"] = ranges["bySlug"][slug]
        tatari.append(rec)

    # 臭潮技能：整條進化線共用，掛在家族上
    families = collections.OrderedDict()
    for t in tatari_raw:
        fam = t["family"].lower()
        if fam in families:
            continue
        hs = t.get("hordeSkills") or {}
        nums = horde_nums.get(t["family"], {})
        families[fam] = {
            "id": fam,
            "zh": zh.get(fam),
            "en": t["family"],
            "element": t["type"],
            "rarity": t["rarity"],
            "maxTier": t["stages"],
            "forms": [x.lower() for x in t["evolutionLine"]],
            "hordeSkills": {
                lv: {**v, **({"numbers": nums[lv]["rows"]} if lv in nums else {})}
                for lv, v in hs.items()
            },
        }

    zobos = []
    for z in pd("zobos.json"):
        zobos.append({
            "id": z["slug"], "en": z["name"], "zh": zobo_zh.get(z["slug"]),
            "bossChallenge": BOSS_CHALLENGE.get(z["slug"]),
            "element": z.get("type"), "boss": z.get("boss"),
            "skill": z.get("skill"), "attackRange": z.get("attackRange"),
            "moveSpeed": z.get("moveSpeed"), "notes": z.get("notes"),
            "description": z.get("description"),
        })
    bo = pd("boss-order.json")
    for zz in (bo.get("preview") or {}).get("zobos", []):
        if not any(x["id"] == zz["slug"] for x in zobos):
            zobos.append({"id": zz["slug"], "en": zz["name"], "zh": zobo_zh.get(zz["slug"]),
                          "element": zz.get("type"), "boss": True, "seasonPreview": True})
    chips = pd("chips.json")

    # 社群陣容（主線／道館／首領挑戰）＋每組第一次出現的日期
    campaign, dojo, boss = read_formations(forms)
    updates = stamp_added(campaign, dojo, boss, f_meta["committed"])

    known = {t["id"] for t in tatari}
    bad_tier = {k: [s for s in v if s not in known] for k, v in cur["tierListTW"].items() if k.startswith("T")}
    bad_tier = {k: v for k, v in bad_tier.items() if v}

    db = {
        "schema": 1,
        "builtAt": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "sources": {
            "planner": {**p_meta, "license": "MIT", "dataOrigin": "https://clashofcritters.wiki.gg （CC BY-SA 4.0）"},
            "formations": {**f_meta, "dataOrigin": "Clash of Critters 官方 Discord 社群貼文（作者回報，非實機驗證）"},
            "zhNames": "stageguidehub.com 台版譯名（站方註明部分名稱尚待核對）",
            "curated": "curated.json 人工整理（games.gg、Bloxodes、LDShop 等攻略）",
        },
        "counts": {"tatari": len(tatari), "families": len(families), "zobos": len(zobos),
                   "campaignFormations": len(campaign), "dojoFormations": len(dojo), "bossFormations": len(boss),
                   "chips": len(chips.get("chips", []))},
        "knowledge": {**cur, "evoTrials": json.load(open(os.path.join(HERE, "evo_trials.json"), encoding="utf-8"))},
        "bossChallengeZh": zobo_zh,
        "tatari": tatari,
        "families": list(families.values()),
        "zobos": zobos,
        "horde": {"currentSeason": {"label": bo.get("label"), "stages": bo.get("stages")},
                  "preview": {k: v for k, v in (bo.get("preview") or {}).items() if k != "zobos"},
                  "chips": chips},
        "formations": {"boardNote": "board[列][欄]，第 0 列最靠近敵人；主線／首領 5×5，道館 4×3。值為塔塔 id。",
                       "campaign": campaign, "dojo": dojo, "boss": boss},
        "newFormations": updates,
        "warnings": {"missingZh": missing_zh, "tierListUnknownIds": bad_tier},
    }
    trials, added = apply_tatadex(db, db["knowledge"]["evoTrials"])
    db["knowledge"]["evoTrials"] = trials
    db["counts"]["tatari"], db["counts"]["families"] = len(db["tatari"]), len(db["families"])
    db["warnings"]["tatadexAdded"] = added
    db["dataVersion"] = db["builtAt"][:10].replace("-", "") + "-" + p_meta["commit"][:7] + f_meta["commit"][:7]
    ddir = os.path.join(out, "data")
    os.makedirs(ddir, exist_ok=True)
    changes = diff(prev_path, db)
    with open(os.path.join(ddir, "tata_db.json"), "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(ddir, "changes.md"), "w", encoding="utf-8") as f:
        f.write(changes)
    log = os.path.join(ddir, "changelog.md")
    old = open(log, encoding="utf-8").read() if os.path.exists(log) else "# 資料更新紀錄\n"
    head, _, rest = old.partition("\n")
    with open(log, "w", encoding="utf-8") as f:
        f.write(head + "\n\n" + changes.replace("# 資料庫更新報告", "## ") + "\n" + rest)
    thumbs(planner, out)
    return db, changes


def thumbs(planner, out):
    try:
        from PIL import Image
    except ImportError:
        print("（沒有 Pillow，略過縮圖）"); return
    for kind, sub in (("tatari", "t"), ("zobo", "z")):
        sd = os.path.join(planner, "data", "images", kind)
        od = os.path.join(out, "img", sub)
        os.makedirs(od, exist_ok=True)
        for fn in os.listdir(sd):
            if not fn.endswith(".png"):
                continue
            dst = os.path.join(od, fn[:-4] + ".webp")
            if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(os.path.join(sd, fn)):
                continue
            im = Image.open(os.path.join(sd, fn)).convert("RGBA")
            im.thumbnail((72, 72))
            im.save(dst, "WEBP", quality=80, method=6)


def diff(prev_path, db):
    lines = [f"# 資料庫更新報告 {db['builtAt']}", ""]
    if not prev_path or not os.path.exists(prev_path):
        lines.append("第一次建置，沒有上一版可比對。")
        prev = None
    else:
        prev = json.load(open(prev_path, encoding="utf-8"))
    for k, v in db["counts"].items():
        pv = prev["counts"].get(k) if prev else None
        mark = "" if pv in (None, v) else f"（上一版 {pv}，{'+' if v - pv > 0 else ''}{v - pv}）"
        lines.append(f"- {k}: {v}{mark}")
    nf = db.get("newFormations") or {}
    if nf:
        lines.append("\n## 新增陣容：" + "、".join(f"{n} {nf[k]} 組" for k, n in (("main", "主線"), ("dojo", "道館"), ("boss", "首領挑戰")) if nf.get(k)))
    if prev:
        for key, label in (("tatari", "塔塔"), ("zobos", "殭屍／首領")):
            old = {x["id"]: x for x in prev[key]}
            new = {x["id"]: x for x in db[key]}
            add = [new[i] for i in new if i not in old]
            gone = [old[i] for i in old if i not in new]
            changed = [i for i in new if i in old and json.dumps(new[i], sort_keys=True) != json.dumps(old[i], sort_keys=True)]
            if add:
                lines.append(f"\n## 新增{label}（{len(add)}）")
                lines += [f"- {x.get('zh') or '（無中文名）'} / {x['en']}（{x.get('element')}）" for x in add]
            if gone:
                lines.append(f"\n## 移除{label}（{len(gone)}）")
                lines += [f"- {x.get('zh') or ''} / {x['en']}" for x in gone]
            if changed:
                lines.append(f"\n## 資料有變動的{label}（{len(changed)}）")
                lines += [f"- {new[i].get('zh') or ''} / {new[i]['en']}" for i in changed[:60]]
        for k in ("planner", "formations"):
            a, b = prev["sources"][k]["commit"], db["sources"][k]["commit"]
            lines.append(f"\n上游 {k}: {'沒有新提交' if a == b else f'{a[:7]} → {b[:7]}（{db['sources'][k]['committed']}）'}")
        if prev["horde"]["currentSeason"]["label"] != db["horde"]["currentSeason"]["label"]:
            lines.append(f"\n## 臭潮賽季切換：{prev['horde']['currentSeason']['label']} → {db['horde']['currentSeason']['label']}")
    w = db["warnings"]
    if w["missingZh"]:
        lines.append(f"\n## ⚠ 缺中文名稱（{len(w['missingZh'])}）：需要到 stageguidehub 補譯名")
        lines.append(", ".join(w["missingZh"]))
    if w["tierListUnknownIds"]:
        lines.append(f"\n## ⚠ 強度榜有對不上的 id：{w['tierListUnknownIds']}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    root = os.path.dirname(HERE)
    ap.add_argument("--src", default=os.path.join(os.path.dirname(root), "_upstream"))
    ap.add_argument("--out", default=os.path.join(root, "docs"))
    ap.add_argument("--prev", default=os.path.join(root, "docs", "data", "tata_db.json"))
    a = ap.parse_args()
    db, ch = build(a.src, a.out, a.prev)
    print(ch)
