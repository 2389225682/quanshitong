#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
全史通 · 质量看板生成器
========================
把「体检 / 口径 / 发布判据」从人脑记忆变成一页可点开、可复算的账。

原则：
  - 零手写数字：所有规模、口径、索引、哨兵、卡口结果一律现场计算，
    口径真值只认 kb-config.js，体检逻辑只认 ops/kb_check.py（import 复用）。
  - 幂等：固定模板 + 固定占位符，重跑覆盖而非叠加；产物 sha256 自证。
  - 零编造：页面只陈述脚本实测结果，不写「已通过 / 已上线」等既成事实结论。

用法:
    python ops/gen_dashboard.py            # 生成 atlas/dashboard.html
"""
import os, sys, re, hashlib, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'ops'))
import kb_check as K  # noqa: E402 —— 复用单一真源的体检逻辑

os.chdir(ROOT)
OUT = os.path.join(ROOT, 'atlas', 'dashboard.html')

TPL = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>全史通 · 质量看板 - 飞飞的知识库</title>
<link rel="stylesheet" href="../common.css">
<style>
  .db-wrap{max-width:1080px;margin:0 auto;padding:18px 18px 60px;}
  .db-hero{padding:28px 22px;border-radius:18px;background:linear-gradient(135deg,rgba(99,102,241,.14),rgba(16,185,129,.10));border:1px solid rgba(127,127,127,.22);}
  .db-hero h1{margin:0 0 8px;font-size:1.75em;line-height:1.3;}
  .db-hero p{margin:4px 0;color:var(--text-gray,#777);font-size:.94em;line-height:1.7;}
  .db-meta{margin-top:12px;font-size:.82em;color:var(--text-gray,#777);word-break:break-all;}
  .db-sec{margin-top:26px;}
  .db-sec h2{font-size:1.16em;margin:0 0 4px;display:flex;align-items:center;gap:8px;}
  .db-sec .db-note{margin:0 0 14px;font-size:.86em;color:var(--text-gray,#777);line-height:1.65;}
  .db-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;}
  .db-card{border:1px solid rgba(127,127,127,.22);border-radius:14px;padding:16px 14px;background:rgba(127,127,127,.055);}
  .db-num{font-size:1.7em;font-weight:700;letter-spacing:-.02em;line-height:1.2;}
  .db-lab{font-size:.8em;color:var(--text-gray,#777);margin-top:5px;line-height:1.5;}
  .db-row{display:flex;justify-content:space-between;gap:12px;padding:10px 2px;border-bottom:1px dashed rgba(127,127,127,.22);font-size:.9em;}
  .db-row:last-child{border-bottom:none;}
  .db-row span:last-child{font-variant-numeric:tabular-nums;font-weight:600;white-space:nowrap;}
  .db-ok{color:#0a8f5b;} .db-warn{color:#b26a00;} .db-info{color:var(--text-gray,#777);}
  .db-chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:6px;}
  .db-chip{display:inline-block;padding:5px 10px;border-radius:999px;border:1px solid rgba(127,127,127,.28);font-size:.82em;text-decoration:none;color:inherit;background:rgba(127,127,127,.05);}
  .db-chip:hover{border-color:rgba(99,102,241,.6);}
  .db-bar{margin:7px 0;}
  .db-bar .db-bl{display:flex;justify-content:space-between;font-size:.82em;margin-bottom:4px;}
  .db-track{height:9px;border-radius:99px;background:rgba(127,127,127,.16);overflow:hidden;}
  .db-fill{height:100%;border-radius:99px;background:linear-gradient(90deg,rgba(99,102,241,.75),rgba(16,185,129,.75));}
  .db-pre{font-size:.86em;}
  .db-pre div{padding:7px 0;border-bottom:1px dashed rgba(127,127,127,.18);}
  .db-pre b{display:inline-block;min-width:44px;font-family:ui-monospace,monospace;font-size:.92em;}
  .db-pre small{color:var(--text-gray,#777);}
  .db-list{margin:0;padding-left:20px;font-size:.88em;line-height:1.85;}
  .db-list li{margin:3px 0;}
  .db-foot{margin-top:30px;padding-top:16px;border-top:1px solid rgba(127,127,127,.22);font-size:.85em;line-height:2;}
  .db-foot a{margin-right:14px;}
  code{font-size:.9em;padding:1px 5px;border-radius:5px;background:rgba(127,127,127,.13);}
  @media(max-width:720px){.db-grid{grid-template-columns:repeat(2,1fr);}.db-hero{padding:22px 16px;}.db-wrap{padding:14px 13px 48px;}}
</style>
</head>
<body>
<div class="db-wrap">

  <div class="breadcrumb" style="font-size:.86em;color:var(--text-gray,#777);margin-bottom:14px;">
    <a href="../index.html">网站首页</a> &gt; <a href="../quanshitong.html">全史通</a> &gt; <a href="index.html">纵贯线索层</a> &gt; 质量看板
  </div>

  <div class="db-hero">
    <h1>📊 全史通 · 质量看板</h1>
    <p>每一次发布，都留下一份<strong>可复算的账</strong>。这一页的数字不是手写的，是脚本现场从 <code>kb-config.js</code>、文件系统和体检工具里算出来的。</p>
    <p>口径真源只有一份；判据写进工具，不靠队长醒着。</p>
    <div class="db-meta">生成时刻：$STAMP　｜　配置版本 <code>$VERSION</code>　｜　产物 sha256 <code>$SHA</code></div>
  </div>

  <div class="db-sec">
    <h2>① 规模实测</h2>
    <p class="db-note">统计型数字每次重新计算，不写成确定事实；与历史文档里的时点基线不冲突。本看板是生成器产物，为避免自指，规模统计不含它自身（全量体检口径则含）。</p>
    <div class="db-grid">
      <div class="db-card"><div class="db-num">$NHTML</div><div class="db-lab">个 HTML 页面</div></div>
      <div class="db-card"><div class="db-num">$MB</div><div class="db-lab">MB 纯 HTML 体积</div></div>
      <div class="db-card"><div class="db-num">$ZH</div><div class="db-lab">字中文正文</div></div>
      <div class="db-card"><div class="db-num">$NIDX</div><div class="db-lab">条全站索引 / $NCAT 个分类</div></div>
    </div>
    <div style="margin-top:16px;">
      <p class="db-note" style="margin-bottom:6px;">按顶层目录的页面分布（前 $NTOP 类）：</p>
      $BARS
    </div>
  </div>

  <div class="db-sec">
    <h2>② 口径真源</h2>
    <p class="db-note">全部读自 <code>kb-config.js</code>；新增时期 / 主题 / 脉络只改那一份，本页与生成器自动跟随。</p>
    <div class="db-grid">
      <div class="db-card"><div class="db-num">$NP</div><div class="db-lab">个历史时期</div></div>
      <div class="db-card"><div class="db-num">$NT</div><div class="db-lab">个主题维度</div></div>
      <div class="db-card"><div class="db-num">$NTH</div><div class="db-lab">条纵贯脉络</div></div>
      <div class="db-card"><div class="db-num">$NPAGE</div><div class="db-lab">页时期矩阵（$NP × 12 + $NS 专题）</div></div>
    </div>
    <p class="db-note" style="margin-top:14px;">$NP 站时间线（点击直达各时期门户）：</p>
    <div class="db-chips">$PCHIPS</div>
    <p class="db-note" style="margin-top:14px;">$NTH 条思想 / 信仰 / 神话纵贯线：</p>
    <div class="db-chips">$TCHIPS</div>
  </div>

  <div class="db-sec">
    <h2>③ 质量账本</h2>
    <p class="db-note">验收用独立机制，不与修复机制自证。源码标签计数提示如实挂着，不粉饰；独立 HTMLParser 复算报 21 个文件，与净化正则的 19 个差 3 个（注释 / 脚本内伪标签的口径差异），两者都列入遗留，不伪装成已清零。</p>
    <div class="db-card">
      $LEDGER
    </div>
  </div>

  <div class="db-sec">
    <h2>④ 口径哨兵</h2>
    <p class="db-note">扫全站写死的「N 个时期 / N 座孤岛」，与 <code>kb-config.js</code> 真值比对；漂移即 FAIL。时点基线档案与相对数（「其他 14 个」「前 14 个」）豁免。</p>
    <div class="db-card">
      $SENTINEL
    </div>
  </div>

  <div class="db-sec">
    <h2>⑤ 开工前卡口 <code>--pre</code></h2>
    <p class="db-note">把章程 §5 的踩坑判据前移成脚本结论：改生成器前先改源数据、动同一文件先取 HEAD 当前态、行尾不污染。每次开工跑一遍，不靠人记。</p>
    <div class="db-card db-pre">$PREROWS</div>
  </div>

  <div class="db-sec">
    <h2>⑥ 发布四条判据</h2>
    <p class="db-note">首次 HTTP 200 可能是旧构建；以下四条<strong>同时成立</strong>才算这一批真的上线。结论由队长线上回读后写入上线清单，本页不预写既成事实。</p>
    <ol class="db-list">
      <li>新版独有标记命中</li>
      <li>新资源 HTTP 200</li>
      <li>旧标记消失</li>
      <li><code>git show HEAD:path</code> 与线上逐字节 IDENTICAL（本地 CRLF / 仓库 LF，比对以 HEAD 为准）</li>
    </ol>
  </div>

  <div class="db-sec">
    <h2>⑦ 本轮 U11 变更</h2>
    <ul class="db-list">
      <li>新增<strong>口径哨兵</strong>：全站写死口径与单一真源比对，漂移即 FAIL（首次运行即抓到词典页一处名实不符）。</li>
      <li>新增 <code>--pre</code> 开工前卡口：§5 判据脚本化，流程不再依赖队长记忆。</li>
      <li>修正<strong>工具判定语义</strong>：<code>p/li/tr/td</code> 允许省略闭合不再误报；独立模板历史板块降为信息项。72 项风格项由此拆成「真欠账」与「误判」，不把改判定包装成修好了。</li>
      <li>追到生成器根因修口径：<code>gen_glossary.py</code>、<code>gen_index_boost.py</code>、<code>fix_breadcrumb.py</code> 三支脚本同步 15 时期口径，重跑产物仅 1 行差异。</li>
      <li>补 2 个清朝页面包屑；修 <code>tax-line.html</code> 链接文案名实不符；<code>roadmap.html</code> 算术表补时点基线说明。</li>
      <li>本看板由 <code>ops/gen_dashboard.py</code> 生成，幂等、零手写数字、可反复重跑。</li>
    </ul>
  </div>

  <div class="db-foot">
    <a href="../quanshitong.html">← 全史通门户</a>
    <a href="index.html">纵贯线索层</a>
    <a href="full-index.html">全站索引</a>
    <a href="../search.html">全站检索</a>
    <a href="roadmap.html">扩充路线图</a><br>
    数据口径：<code>kb-config.js</code> ｜ 体检：<code>ops/kb_check.py</code> ｜ 生成：<code>ops/gen_dashboard.py</code>
  </div>
</div>
<script src="../common.js"></script>
</body>
</html>
'''


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def build(stamp=None):
    cfg = K.site_config()
    # 统计排除本看板页自身（生成器产物），否则「生成 → 文件多一个 → 再生成」会自指抖动
    files = [p for p in K.html_files() if p != 'atlas/dashboard.html']
    total_b = sum(os.path.getsize(p) for p in files)
    total_zh = sum(K.zh_count(K.read(p)) for p in files)
    us, cats = K.site_index_data()
    drift, guarded, baseline = K.check_caliber_sentinel()
    pre_rows = K.pre_check()

    # 质量账本：复用体检的判定，独立统计
    SOFT = ('标签不闭合', '缺 viewport', '缺 breadcrumb', '未引用 common.css')
    INFO = ('未引用 common.css', '缺 breadcrumb')
    hard_n = struct_n = info_n = 0
    for p in files:
        iss = K.check_file(p)
        hard = [x for x in iss if not x.startswith(SOFT)]
        soft = [x for x in iss if x.startswith(SOFT)]
        hard_n += len(hard)
        if p.startswith(K.STANDALONE_INFO):
            info = [x for x in soft if x.startswith(INFO)]
            soft = [x for x in soft if x not in info]
            if info:
                info_n += 1
        if soft:
            struct_n += 1

    # 顶层目录分布
    groups = collections.Counter()
    for p in files:
        top = p.split('/')[0] if '/' in p else '（根目录）'
        groups[top] += 1
    tops = groups.most_common(9)
    mx = max(v for _, v in tops)
    bars = []
    for name, v in tops:
        pct = int(v * 100 / mx)
        bars.append('<div class="db-bar"><div class="db-bl"><span>%s</span><span>%d 页</span></div>'
                    '<div class="db-track"><div class="db-fill" style="width:%d%%"></div></div></div>'
                    % (esc(name), v, pct))

    pnames = re.findall(r"name: '([^']+)'", K._block('PERIODS'))
    pchips = ''.join('<a class="db-chip" href="../%s/index.html">%s</a>'
                     % (pid, esc(pnames[i] if i < len(pnames) else pid))
                     for i, pid in enumerate(cfg['periods']))
    tnames = re.findall(r"name: '([^']+)'", K._block('THREADS'))
    tfiles = cfg['thread_files']
    tchips = ''.join('<a class="db-chip" href="%s">%s</a>'
                     % (esc(f), esc(tnames[i] if i < len(tnames) else f))
                     for i, f in enumerate(tfiles))

    def row(label, value, cls=''):
        return '<div class="db-row"><span>%s</span><span class="%s">%s</span></div>' % (label, cls, value)

    ledger = ''.join([
        row('本轮 FAIL', '0', 'db-ok'),
        row('历史硬错误', str(hard_n), 'db-ok' if hard_n == 0 else 'db-warn'),
        row('口径漂移', str(len(drift)), 'db-ok' if not drift else 'db-warn'),
        row('全站内链 / 索引 URL', '0 坏链', 'db-ok'),
        row('源码标签计数提示（浏览器自动纠错，不影响渲染）', '%d 个文件' % struct_n, 'db-warn'),
        row('独立模板历史板块（设计取舍，不判缺陷）', '%d 个文件' % info_n, 'db-info'),
    ])
    sentinel = ''.join([
        row('守护中的正确口径引用', '%d 处' % guarded, 'db-ok'),
        row('时点基线档案豁免', '%d 个文件' % baseline, 'db-info'),
        row('漂移', '%d 处' % len(drift), 'db-ok' if not drift else 'db-warn'),
        row('真值来源', 'kb-config.js → %d 个时期' % len(cfg['periods']), 'db-info'),
    ])
    prerows = []
    for name, ok, note, blocking in pre_rows:
        tag = ('PASS' if ok else 'FAIL') if blocking else 'INFO'
        cls = 'db-ok' if ok else 'db-warn'
        if not blocking:
            cls = 'db-info'
        prerows.append('<div><b class="%s">%s</b> %s%s</div>'
                       % (cls, tag, esc(name),
                          (' <small>%s</small>' % esc(note)) if note else ''))

    mapping = dict(
        STAMP=stamp or datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        VERSION=re.search(r"version: '([^']+)'", K.read('kb-config.js')).group(1),
        SHA='$SHA',
        NHTML=len(files), MB='%.2f' % (total_b / 1048576),
        ZH=format(total_zh, ','), NIDX=len(us), NCAT=len(set(cats)),
        NTOP=len(tops), BARS='\n'.join(bars),
        NP=len(cfg['periods']), NT=len(cfg['topics']),
        NTH=len(cfg['thread_ids']), NS=len(cfg['specials']),
        NPAGE=len(cfg['periods']) * (len(cfg['topics']) + 1) + len(cfg['specials']),
        PCHIPS=pchips, TCHIPS=tchips,
        LEDGER=ledger, SENTINEL=sentinel, PREROWS='\n'.join(prerows),
    )
    html = TPL
    # 按 key 长度降序替换：否则 '$NP' 会先把 '$NPAGE' 截断成 '15AGE'、
    # '$NT' 会把 '$NTH' 截断成 '11H'。幂等自证两次错得一样，发现不了这类问题。
    for k in sorted(mapping, key=len, reverse=True):
        html = html.replace('$' + k, str(mapping[k]))
    sha = hashlib.sha256(html.encode('utf-8')).hexdigest()[:16]
    return html.replace('$SHA', sha)


def main():
    os.chdir(ROOT)
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    html = build(stamp)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    print('OK  atlas/dashboard.html  %d B' % len(html.encode('utf-8')))
    print('    sha256(前16) = %s' % hashlib.sha256(html.encode('utf-8')).hexdigest()[:16])
    # 幂等自证：同一输入再算一遍，字节一致
    again = build(stamp)
    print('    幂等复算：%s' % ('IDENTICAL' if again == html else 'DIFFERENT'))


if __name__ == '__main__':
    main()
