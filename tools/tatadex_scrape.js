// 在 Chrome 開 https://tatadex.org/zh-hant/tatari/ 後，用 javascript_tool 貼上執行（每週資料庫更新用）。
// 只抓公開 HTML 頁（robots.txt 禁止 /api/，這裡不碰），3 個併發、每頁間隔 250ms，失敗重試 3 次。
// 完成後 window._tdx = {done, tatari:{path:{title,text}}, pages:{...}, chunks:[base64 gzip 分段]}。
// 取出方式：window._tdxShow(i) 會在頁面放一個 <article>（內容後面補 # 讓輸出夠大會存成檔案），
// 用 browser_batch 連續呼叫 get_page_text 三次，輸出檔再交給 data/tatadex_import.py。
(() => {
  const S = window._tdx = { done: false, tatari: {}, pages: {}, errors: [], startedAt: new Date().toISOString() };
  const box = document.createElement('div');
  box.style.cssText = 'position:absolute;left:-20000px;top:0;width:1200px';
  document.body.appendChild(box);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  async function grab(path) {
    for (let a = 0; a < 4; a++) {
      const r = await fetch(path);
      if (r.status === 404) return null;
      if (!r.ok) { await sleep(1500 * (a + 1)); continue; }
      const h = await r.text();
      const d = new DOMParser().parseFromString(h, 'text/html');
      const m = d.querySelector('main') || d.body;
      m.querySelectorAll('script,style,svg,noscript').forEach(x => x.remove());
      const el = document.createElement('div'); box.appendChild(el); el.appendChild(m);
      const out = { title: (d.querySelector('title') || {}).textContent || '', text: el.innerText };
      el.remove();
      return out;
    }
    S.errors.push(path); return null;
  }
  async function pool(paths, into) {
    const q = [...paths];
    const w = async () => { while (q.length) { const p = q.shift(); const r = await grab(p); if (r) into[p] = r; await sleep(250); } };
    await Promise.all([w(), w(), w()]);
  }
  (async () => {
    const sm = await (await fetch('/sitemap.xml')).text();
    const slugs = [...new Set([...sm.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => new URL(m[1]).pathname.split('/').filter(Boolean))
      .filter(p => p[0] === 'zh' && p[1] === 'tatari' && p[2]).map(p => p[2]))];
    await pool(slugs.map(s => '/zh-hant/tatari/' + s + '/'), S.tatari);
    // 進化線頁：以各塔塔「進化鏈」第一階的 slug 為準（tatadex 只有部分進化線有頁面，404 會略過）
    const first = new Set();
    for (const [p, r] of Object.entries(S.tatari)) {
      const slug = p.split('/').filter(Boolean).pop();
      const k = r.text.indexOf('进化链\n1 阶\n');   // 頁首也有「1 阶」，要從進化鏈那段找
      if (k < 0) continue;
      const t1 = r.text.slice(k + '进化链\n1 阶\n'.length).split('\n')[0].trim();
      if (r.title.startsWith(t1 + '（')) first.add(slug);
    }
    const pages = [...first].map(s => '/zh-hant/evolutions/' + s + '/').concat(
      ['/zh-hant/foods/', '/zh-hant/monsters/', '/zh-hant/bosses/', '/zh-hant/chips/', '/zh-hant/tier-lists/', '/zh-hant/events/', '/zh-hant/badge-dojo/', '/zh-hant/sources/']);
    const tl = [...sm.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => new URL(m[1]).pathname).filter(p => /^\/zh\/tier-lists\/[^/]+\/$/.test(p)).map(p => p.replace('/zh/', '/zh-hant/'));
    await pool(pages.concat(tl), S.pages);
    const gz = async obj => {
      const st = new Blob([JSON.stringify(obj)]).stream().pipeThrough(new CompressionStream('gzip'));
      const b = new Uint8Array(await new Response(st).arrayBuffer()); let bin = '';
      for (let i = 0; i < b.length; i += 8192) bin += String.fromCharCode(...b.subarray(i, i + 8192));
      return btoa(bin);
    };
    const b64 = await gz({ fetchedAt: S.startedAt, tatari: S.tatari, pages: S.pages, errors: S.errors });
    S.chunks = b64.match(/.{1,45000}/g);
    S.done = true;
  })();
  window._tdxShow = i => {
    document.querySelectorAll('article.tdxdump').forEach(x => x.remove());
    const a = document.createElement('article'); a.className = 'tdxdump';
    a.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:99999;overflow:auto;word-break:break-all;padding:16px';
    a.textContent = '@@C' + i + '@@' + S.chunks[i] + '@@E@@' + '#'.repeat(20000);
    document.body.appendChild(a); return S.chunks.length;
  };
  return 'started';
})();
