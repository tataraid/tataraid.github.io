"""把 tools/tatadex_scrape.js 匯出的分段（get_page_text 存下來的檔案）組回 data/tatadex_raw/。

  python3 data/tatadex_import.py <get_page_text 輸出檔> [更多檔案…]

檔案內容裡有 @@C<i>@@<base64>@@E@@，可以分散在多個檔案；全部分段到齊才會寫入。
"""
import base64, gzip, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "tatadex_raw")

chunks = {}
for fn in sys.argv[1:]:
    txt = open(fn, encoding="utf-8").read()
    try:
        d = json.loads(txt)
        if isinstance(d, list):
            txt = "".join(x.get("text", "") for x in d if isinstance(x, dict))
    except ValueError:
        pass
    for m in re.finditer(r"@@C(\d+)@@([A-Za-z0-9+/=]+)@@E@@", txt):
        chunks.setdefault(int(m.group(1)), m.group(2))   # 同一段出現多次時取第一次
if not chunks:
    sys.exit("找不到任何分段")
n = max(chunks) + 1
miss = [i for i in range(n) if i not in chunks]
if miss:
    sys.exit("缺少分段：%s（最後一段之後也可能還有，請確認 window._tdx.chunks.length）" % miss)
data = json.loads(gzip.decompress(base64.b64decode("".join(chunks[i] for i in range(n)))))
os.makedirs(RAW, exist_ok=True)
json.dump(data["tatari"], open(os.path.join(RAW, "tatari.json"), "w"), ensure_ascii=False)
json.dump(data["pages"], open(os.path.join(RAW, "pages.json"), "w"), ensure_ascii=False)
json.dump({"fetchedAt": data.get("fetchedAt", "")[:10], "errors": data.get("errors", [])}, open(os.path.join(RAW, "meta.json"), "w"), ensure_ascii=False)
print("塔塔頁 %d、其他頁 %d、失敗 %d" % (len(data["tatari"]), len(data["pages"]), len(data.get("errors", []))))
