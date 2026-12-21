"""把 tatadex.org 抓下來的頁面文字（data/tatadex_raw/*.json）整理成 data/tatadex.json。

tatadex 的頁面原文是簡體（繁體版是前端才轉換），這裡用 OpenCC s2tw 轉成繁體。
塔塔名字以工具現有的台版譯名為準；tatadex 的名字放進 zhCN（國服譯名，轉繁體）當別名。

  python3 data/tatadex_parse.py        （在 repo 根目錄執行）
"""
import json, os, re, sys
from opencc import OpenCC

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "tatadex_raw")
cc = OpenCC("s2tw")
T = lambda s: re.sub(r"(\d)只", r"\1隻", cc.convert(s)) if s else s   # 量詞「隻」（OpenCC 不會轉）
# 2026-12 起 tatadex 的 /zh-hant/ 頁面改成伺服器端直接輸出繁體（標籤也變成「下一階段進化條件」「可餵食物」等），
# 先一律轉回簡體再用原本的簡體標籤解析，輸出時再由 T() 轉成台灣繁體；舊的簡體原文轉了也不變。
t2s = OpenCC("t2s")
S = lambda s: t2s.convert(s) if s else s

EL = {"火": "Fire", "水": "Water", "草": "Grass", "岩": "Rock", "电": "Lightning", "電": "Lightning"}
ROLE = {"输出": "Damage", "輸出": "Damage", "坦克": "Tank", "守护": "Guardian", "守護": "Guardian",
        "辅助": "Support", "輔助": "Support", "治疗": "Healer", "治療": "Healer", "特化": "Specialist"}
RAR = {"稀有": "Rare", "普通": "Common", "史诗": "Epic", "传说": "Legendary"}


def lines(t):
    return [x.strip() for x in t.split("\n")]


def block(L, start, ends):
    """取 start 那一行之後、到任一 ends 開頭的行為止。"""
    try:
        i = L.index(start)
    except ValueError:
        return []
    out = []
    for x in L[i + 1:]:
        if any(x.startswith(e) for e in ends):
            break
        out.append(x)
    return out


def paras(seg):
    """以空行分段，回傳非空段落。"""
    out, cur = [], []
    for x in seg + [""]:
        if x:
            cur.append(x)
        elif cur:
            out.append(" ".join(cur)); cur = []
    return out


def parse_tatari(slug, r):
    L = lines(S(r["text"]))
    m = re.match(r"(.+?)（(.*?)）", S(r.get("title", "")))
    d = {"id": slug, "zhCN": T(m.group(1)) if m else None, "en": m.group(2) if m and m.group(2) else None}
    # 狀態行：已核验 / 待核验 · 日期或版本
    st = next((x for x in L if re.match(r"(已核|待核)", x)), "")
    d["verified"] = st.startswith("已核")
    d["checked"] = st.split("·", 1)[1].strip() if "·" in st else ""
    i = L.index(st) if st else 0
    head = [x for x in L[i + 1:i + 12]]
    for x in head:
        if x.endswith("元素") and x[0] in EL: d["element"] = EL[x[0]]
        elif x in ROLE: d["role"] = ROLE[x]
        elif re.fullmatch(r"\d 阶", x): d["tier"] = int(x[0])
        elif x in RAR: d["rarity"] = RAR[x]
    # 描述：稀有度之後到「推荐这只塔塔」
    desc = block(L, next((x for x in head if x in RAR), ""), ["推荐这只塔塔", "推薦這隻塔塔"])
    d["desc"] = T(" ".join(x for x in desc if x))
    # 基礎技能：票數之後到「查看参数」
    j = next((k for k, x in enumerate(L) if re.fullmatch(r"\d+ 票", x)), None)
    if j is not None:
        seg = []
        for x in L[j + 1:]:
            if x.startswith("查看参数") or x.startswith("查看參數") or x in ("动作", "動作"):
                break
            seg.append(x)
        ps = paras(seg)
        if ps:
            d["skill"] = {"name": T(ps[0]), "text": T(ps[1]) if len(ps) > 1 else "",
                          "effects": [{"name": T(ps[k]), "text": T(ps[k + 1]) if k + 1 < len(ps) else ""} for k in range(2, len(ps), 2)]}
    # 進化鏈
    ch = block(L, "进化链", ["培育关联", "下一阶段", "可喂食物"]) or block(L, "進化鏈", ["培育關聯", "下一阶段", "可喂食物"])
    d["chainCN"] = [T(ch[k + 1]) for k in range(0, len(ch) - 1, 2) if re.fullmatch(r"\d 阶", ch[k])]
    # 下一階段進化條件
    nx = block(L, "下一阶段进化条件", ["可喂食物", "臭潮来袭", "继续探索"])
    d["nextTrial"] = [T(x) for x in nx if x]
    # 可餵食物
    fd = block(L, "可喂食物", ["臭潮来袭", "继续探索"])
    d["foods"] = [T(x) for x in fd if x]
    # 臭潮進階技能
    hz = {}
    for key, mark in (("level3", "进阶 1"), ("level5", "进阶 2"), ("level7", "终极技能")):
        k = next((n for n, x in enumerate(L) if x.startswith(mark)), None)
        if k is None:
            continue
        seg = []
        for x in L[k + 2:]:
            if x.startswith("查看参数") or x.startswith("进阶 ") or x.startswith("终极技能") or x.startswith("继续探索"):
                break
            seg.append(x)
        ps = paras(seg)
        if ps:
            hz[key] = {"name": T(ps[0]), "text": T(ps[1]) if len(ps) > 1 else "",
                       "effects": [{"name": T(ps[q]), "text": T(ps[q + 1]) if q + 1 < len(ps) else ""} for q in range(2, len(ps), 2)]}
    d["horde"] = hz
    # 餵養強化：品級、屬性、解鎖星數
    fe = block(L, "喂养强化", ["上一个塔塔"])
    rows, k = [], 0
    fe = [x for x in fe if x and not x.startswith("按解锁") and x != "初"]
    while k < len(fe) - 1:
        g, stat = fe[k], fe[k + 1]
        if re.fullmatch(r"S{0,3}[A-E]?|SS|SSS", g) and re.match(r"(攻击|生命|防御) \+\d+%", stat):
            unlock = fe[k + 2] if k + 2 < len(fe) else ""
            stars = int(unlock.split()[0]) if re.match(r"\d+ ★", unlock) else 0
            rows.append({"grade": g, "stat": T(stat), "stars": stars})
            k += 3 + (1 if stars else 0)
        else:
            k += 1
    d["feeding"] = rows
    return d


def parse_evo(fid, r):
    L = lines(S(r["text"]))
    d = {"family": fid, "steps": []}
    v = next((k for k, x in enumerate(L) if x == "最後核驗" or x == "最后核验"), None)
    d["checked"] = L[v + 1] if v is not None and v + 1 < len(L) else ""
    k = next((n for n, x in enumerate(L) if x in ("逐阶任務", "逐阶任务")), None)
    if k is None:
        return d
    cur = None
    for x in L[k + 1:]:
        if not x or x in ("試煉條件", "试炼条件") or x.startswith("按順序") or x.startswith("按顺序"):
            continue
        m = re.fullmatch(r"(\d)→(\d)", x)
        if m:
            cur = {"from": int(m.group(1)), "to": int(m.group(2)), "fromName": "", "toName": "", "verified": None, "stars": None, "tasks": []}
            d["steps"].append(cur); continue
        if cur is None:
            continue
        if x.endswith("進化至") or x.endswith("进化至"):
            cur["fromName"] = T(x[:-3]); continue
        if x.endswith("→"):                       # 2026-12 新版：「微光萤 →」下一行是目標
            cur["fromName"] = T(x[:-1].strip()); continue
        if x in ("完成以下所有任务", "完成以下任意任务"):
            continue
        x = re.sub(r"\s*活动详情 ↗", "", x).strip()
        if not x:
            continue
        if x in ("已核驗", "已核验", "待核驗", "待核验"):
            cur["verified"] = x.startswith("已"); continue
        m = re.match(r"達到 (\d+) 星後解锁|达到 (\d+) 星后解锁", x)
        if m:
            cur["stars"] = int(m.group(1) or m.group(2)); continue
        if not cur["toName"] and cur["verified"] is None:
            cur["toName"] = T(x); continue
        if x in ("限時活動使用活動道具數量", "限时活动使用活动道具数量"):   # 舊版單獨一行的標題；新版整句是任務內容
            continue
        if re.match(r"(相關|相关|继续|繼續|關聯|关联|常見|常见)", x):
            break
        cur["tasks"].append(T(x))
    return d


def main():
    tat = json.load(open(os.path.join(RAW, "tatari.json")))
    evo = json.load(open(os.path.join(RAW, "pages.json")))
    out = {"source": "https://tatadex.org/zh-hant/", "fetchedAt": json.load(open(os.path.join(RAW, "meta.json")))["fetchedAt"],
           "tatari": {}, "evolutions": {}, "pages": {}}
    for path, r in tat.items():
        slug = path.rstrip("/").split("/")[-1]
        if r.get("text"):
            out["tatari"][slug] = parse_tatari(slug, r)
    for path, r in evo.items():
        p = path.rstrip("/").split("/")
        if "/evolutions/" in path and len(p) >= 4 and r.get("text"):
            out["evolutions"][p[-1]] = parse_evo(p[-1], r)
        elif r.get("text"):
            out["pages"][path] = {"title": T(r.get("title", "")), "text": T(r["text"])}
    json.dump(out, open(os.path.join(HERE, "tatadex.json"), "w"), ensure_ascii=False, indent=1)
    bad = [s for s, d in out["tatari"].items() if not d.get("element") or not d.get("tier")]
    print(f"塔塔 {len(out['tatari'])}、進化線 {len(out['evolutions'])}、其他頁 {len(out['pages'])}；欄位不完整 {len(bad)}：{bad[:10]}")


if __name__ == "__main__":
    main()
