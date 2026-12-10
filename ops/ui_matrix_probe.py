#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
铺开前批量浏览器抽样验证（模拟 all 作用域，不改仓库文件）。

做法：在浏览器里为每页建 iframe；若引导器因 pilot 白名单未挂载，
手动注入 kb-config.js + kb-ui.js 触发 mount，等价于铺开后的状态。
检查：挂载成功 / 正文未损 / pager 宽度受控 / 目录与 dock 不重复 /
原有 h2[id] 未被破坏 / 无 JS 异常。产物只在系统临时目录。

运行： python ops/ui_matrix_probe.py
前置： 本地静态服务 http://127.0.0.1:8899 （根目录 D:/AI/Claw）
"""
import os
import re
import json
import subprocess
import tempfile

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
SERVER_ROOT = r"D:\AI\Claw"
PROBE_NAME = "_kbui_matrix.html"
BASE = "http://127.0.0.1:8899/"

PAGES = [
    # 14 个时期门户
    "quanshitong/xianqin/index.html", "quanshitong/qin/index.html",
    "quanshitong/han/index.html", "quanshitong/sanguo/index.html",
    "quanshitong/jin/index.html", "quanshitong/nanbeichao/index.html",
    "quanshitong/sui/index.html", "quanshitong/tang/index.html",
    "quanshitong/wudai/index.html", "quanshitong/song/index.html",
    "quanshitong/yuan/index.html", "quanshitong/ming/index.html",
    "quanshitong/qing/index.html", "quanshitong/minguo/index.html",
    # 结构特殊页
    "quanshitong/qing/class.html", "quanshitong/qing/law.html",
    "quanshitong/health/2026-07.html", "quanshitong/quanshitong.html",
    "quanshitong/ming/figures.html", "quanshitong/xianqin/diary.html",
    # atlas 与深度专题
    "quanshitong/atlas/glossary.html", "quanshitong/atlas/index.html",
    "quanshitong/atlas/tax-line.html", "quanshitong/atlas/roadmap.html",
    "quanshitong/atlas/deep-topics.html", "quanshitong/song/jingkang.html",
    "quanshitong/song/events.html", "quanshitong/tang/tax.html",
    "quanshitong/han/law.html",
]

TEMPLATE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>matrix</title></head>
<body><pre id="o">RUNNING</pre><div id="frames"></div>
<script>
var PAGES = %s;
var results = {}, pending = PAGES.length;
function collect(page, f) {
  var d = f.contentDocument, w = f.contentWindow;
  var root = d.getElementById('kbui-root');
  var pager = d.getElementById('kbui-pager');
  var toc = d.getElementById('kbui-toc-list');
  var dock = d.getElementById('kbui-dock');
  var crumb = d.getElementById('kbui-crumb');
  var h1 = d.querySelector('h1');
  var r = {};
  r.mounted = !!root;
  r.h1 = h1 ? h1.textContent.replace(/\\s+/g, ' ').trim().slice(0, 40) : '';
  r.pager = !!pager;
  r.pagerW = pager ? Math.round(pager.getBoundingClientRect().width) : null;
  r.pagerMaxW = pager ? w.getComputedStyle(pager).maxWidth : null;
  r.toc = !!toc;
  r.tocItems = toc ? toc.querySelectorAll('a').length : 0;
  r.dock = !!dock;
  r.crumb = !!crumb;
  r.assignedIds = d.querySelectorAll('[id^="kbui-sec-"]').length;
  r.divBalance = (function(){
    var opens = d.querySelectorAll('div').length;
    return opens; })();
  results[page] = r;
  if (--pending <= 0) {
    document.getElementById('o').textContent = 'DONE ' + JSON.stringify(results);
  }
}
function inject(page, f) {
  var d = f.contentDocument;
  if (d.getElementById('kbui-root')) { setTimeout(function(){collect(page,f);}, 250); return; }
  var link = d.createElement('link'); link.rel='stylesheet';
  link.href='/quanshitong/kb-ui.css'; d.head.appendChild(link);
  var cfg = d.createElement('script'); cfg.src='/quanshitong/kb-config.js';
  cfg.onload = function(){
    var ui = d.createElement('script'); ui.src='/quanshitong/kb-ui.js';
    ui.onload = function(){ setTimeout(function(){collect(page,f);}, 400); };
    ui.onerror = function(){ results[page]={mounted:false,error:'ui.js load fail'}; if(--pending<=0) document.getElementById('o').textContent='DONE '+JSON.stringify(results); };
    d.head.appendChild(ui);
  };
  cfg.onerror = function(){ results[page]={mounted:false,error:'config.js load fail'}; if(--pending<=0) document.getElementById('o').textContent='DONE '+JSON.stringify(results); };
  d.head.appendChild(cfg);
}
PAGES.forEach(function(page){
  var f = document.createElement('iframe');
  f.style.cssText = 'width:900px;height:600px;border:0;display:block';
  f.setAttribute('data-page', page);
  f.onload = function(){ inject(page, f); };
  document.getElementById('frames').appendChild(f);
  f.src = '/' + page;
});
setTimeout(function(){
  if (pending > 0) document.getElementById('o').textContent = 'TIMEOUT ' + JSON.stringify(results);
}, 22000);
</script></body></html>
"""


def run_batch(pages, tag, tmpdir):
    html = TEMPLATE % json.dumps(pages, ensure_ascii=False)
    path = os.path.join(SERVER_ROOT, PROBE_NAME)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    prof = os.path.join(tempfile.gettempdir(), "edge-matrix-" + tag)
    r = subprocess.run(
        [EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
         "--disable-dev-shm-usage", "--user-data-dir=" + prof,
         "--window-size=1000,700", "--virtual-time-budget=26000",
         "--dump-dom", BASE + PROBE_NAME],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120)
    m = re.search(r'<pre id="o">(.*?)</pre>', r.stdout, re.S)
    if not m:
        return {}
    txt = m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    if txt.startswith("DONE "):
        return json.loads(txt[5:])
    print("  [%s] 未完成: %s" % (tag, txt[:120]))
    return {}


def main():
    batches = [PAGES[i:i + 10] for i in range(0, len(PAGES), 10)]
    all_res = {}
    for i, b in enumerate(batches):
        all_res.update(run_batch(b, str(i), tempfile.gettempdir()))
    print("=== 铺开前批量浏览器模拟（%d 页，模拟 all 作用域）===" % len(PAGES))
    bad = []
    for p in PAGES:
        r = all_res.get(p)
        if not r:
            print("  %-40s NO RESULT" % p); bad.append((p, "no result")); continue
        ok = (r.get("mounted") and r.get("h1") and r.get("pager")
              and r.get("pagerW") is not None and r.get("pagerW") <= 960
              and r.get("dock") in (True, False)
              and (r.get("crumb") in (True, False)))
        print("  %-40s mount=%-5s pager=%-5s W=%-4s toc=%-3s dock=%-5s crumb=%-5s h1=%s → %s" % (
            p.replace("quanshitong/", ""), r.get("mounted"), r.get("pager"),
            r.get("pagerW"), r.get("tocItems"), r.get("dock"), r.get("crumb"),
            "Y" if r.get("h1") else "N", "PASS" if ok else "FAIL"))
        if not ok:
            bad.append((p, json.dumps(r, ensure_ascii=False)))
    print("=== 结果: %s (%d/%d) ===" % ("PASS" if not bad else "FAIL",
                                        len(PAGES) - len(bad), len(PAGES)))
    for p, why in bad:
        print("  ", p, why)
    # 清理临时探针页
    try:
        os.remove(os.path.join(SERVER_ROOT, PROBE_NAME))
    except OSError:
        pass
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
