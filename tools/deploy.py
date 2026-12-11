#!/usr/bin/env python3
"""部署工具：src/index.html → 測試服 / 正式服

  python3 tools/deploy.py test 0.2.1     產生測試服 docs/test/index.html（版本 0.2.1）
  python3 tools/deploy.py prod           把「目前測試服那一版」原封不動推到正式服 docs/index.html，並打 git tag prod-v版本
  python3 tools/deploy.py rollback 0.2.0 正式服退回 prod-v0.2.0 那一版
  python3 tools/deploy.py status         顯示測試服、正式服目前版本與正式版歷史

部署後還要 git commit + push 才會上線（GitHub Pages 約 1～2 分鐘）。
測試服網址：https://dinghantsai.github.io/tata-guide/test/
正式服網址：https://dinghantsai.github.io/tata-guide/
"""
import sys, os, re, subprocess, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "index.html")
TEST = os.path.join(ROOT, "docs", "test", "index.html")
PROD = os.path.join(ROOT, "docs", "index.html")
LOG = os.path.join(ROOT, "docs", "releases.md")


def ver_of(path):
    if not os.path.exists(path):
        return None
    m = re.search(r"const APP_VERSION='([^']+)'", open(path, encoding="utf-8").read())
    return m.group(1) if m else None


def env_of(path):
    m = re.search(r"const ENV='([^']+)'", open(path, encoding="utf-8").read()) if os.path.exists(path) else None
    return m.group(1) if m else None


def test(version):
    s = open(SRC, encoding="utf-8").read()
    if "__ENV__" not in s or "__VERSION__" not in s:
        sys.exit("src/index.html 缺少 __ENV__ 或 __VERSION__ 佔位字")
    s = s.replace("__ENV__", "test").replace("__VERSION__", version)
    os.makedirs(os.path.dirname(TEST), exist_ok=True)
    open(TEST, "w", encoding="utf-8").write(s)
    print(f"測試服 → v{version}")


def prod():
    v = ver_of(TEST)
    if not v:
        sys.exit("測試服還沒有版本")
    s = open(TEST, encoding="utf-8").read().replace("const ENV='test'", "const ENV='prod'", 1)
    open(PROD, "w", encoding="utf-8").write(s)
    line = f"- v{v}　{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} 上線正式服\n"
    old = open(LOG, encoding="utf-8").read() if os.path.exists(LOG) else "# 正式服版本紀錄\n\n"
    head, _, rest = old.partition("\n\n")
    open(LOG, "w", encoding="utf-8").write(head + "\n\n" + line + rest)
    print(f"正式服 → v{v}（commit 後請打 tag：git tag prod-v{v}）")


def rollback(v):
    tag = f"prod-v{v}"
    try:
        s = subprocess.run(["git", "show", f"{tag}:docs/index.html"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError:
        sys.exit(f"找不到 {tag}")
    open(PROD, "w", encoding="utf-8").write(s)
    print(f"正式服退回 v{v}")


def status():
    print("測試服:", ver_of(TEST), env_of(TEST))
    print("正式服:", ver_of(PROD), env_of(PROD))
    tags = subprocess.run(["git", "tag", "-l", "prod-v*", "--sort=-creatordate"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    print("正式版 tag:", ", ".join(tags[:15]) or "（無）")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "test" and len(a) == 2:
        test(a[1])
    elif cmd == "prod":
        prod()
    elif cmd == "rollback" and len(a) == 2:
        rollback(a[1])
    elif cmd == "status":
        status()
    else:
        sys.exit(__doc__)
