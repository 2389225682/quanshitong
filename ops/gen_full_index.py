#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_full_index.py — 程序化生成全站索引与检索数据（零编造、幂等）。

产出（四个产物全部由本脚本统一生成，重复运行结果逐字节一致）：
  site-index.js          全站入口数据（window.KB_INDEX），供 search.html 纯前端检索
  atlas/full-index.html  静态全站索引页，按分类分组，逐条实查目标文件
  search.html            纯前端检索页（交互代码内置于模板，无外部 CDN 依赖）

原则：
  1. 标题一律取自页面自身的 <h1> 或 <title>，不另写文案、不臆造关键词。
  2. 每条记录的 u 都是真实存在的文件，生成时 assert 实查。
  3. 入口只收在门户 #atlas-nav，不另造第二套导航。
  4. 两页均不引用外部 CDN；字体回退 common.css 的 --font-sans / --font-serif。
  5. 分类以目录结构为来源：时期页统一归入「时期 · 朝代」，主题名并入关键词，
     避免把每个主题页拆成只有一个条目的碎分组（原 187 组 -> 约 22 组）。
  6. full-index.html 两级展示：一级按时期 / 类目分卷（每卷一个 h2），二级卷内
     紧凑表格列各页，页首给卷内锚点目录；SPECIALS 深度专题单列一类，不混进时期卷。

时期 / 主题命名与 kb-config.js 的 PERIODS / TOPICS 逐项核对一致；
生成器保留本地常量副本以保证独立可运行，不去解析另一个 JS 文件。

用法：python ops/gen_full_index.py
"""
import os
import io
import json
import re
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERIODS = ['xianqin', 'qin', 'han', 'sanguo', 'jin', 'nanbeichao', 'sui', 'tang',
           'wudai', 'song', 'yuan', 'ming', 'qing', 'minguo', 'xinz']
PERIOD_NAMES = {
    'xianqin': '先秦', 'qin': '秦朝', 'han': '汉朝', 'sanguo': '三国', 'jin': '晋朝',
    'nanbeichao': '南北朝', 'sui': '隋朝', 'tang': '唐朝', 'wudai': '五代十国',
    'song': '宋朝', 'yuan': '元朝', 'ming': '明朝', 'qing': '清朝',
    'minguo': '民国', 'xinz': '新中国'
}
TOPIC_NAMES = {
    'index.html': '时期门户', 'institution.html': '国家机构', 'military.html': '军政制度',
    'tax.html': '税收政策', 'law.html': '法律制度', 'life.html': '百姓生活',
    'class.html': '社会阶级', 'foreign.html': '对外关系', 'price.html': '物价参考',
    'events.html': '历史大事记', 'figures.html': '关键人物', 'diary.html': '穿越体验'
}
EXCLUDE = {'ops/ping-20261209.html'}


class Meta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ''
        self.h1 = ''
        self._in_title = False
        self._in_h1 = False

    def handle_starttag(self, tag, attrs):
        if tag == 'title': self._in_title = True
        if tag == 'h1': self._in_h1 = True

    def handle_endtag(self, tag):
        if tag == 'title': self._in_title = False
        if tag == 'h1': self._in_h1 = False

    def handle_data(self, data):
        if self._in_title: self.title += data
        if self._in_h1: self.h1 += data


def clean(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def html_files():
    out = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in ('.git', 'node_modules', '.workbuddy')]
        for fn in fns:
            if not fn.endswith('.html'): continue
            rel = os.path.relpath(os.path.join(dp, fn), ROOT).replace('\\', '/')
            if rel.startswith('_') or rel in EXCLUDE: continue
            out.append(rel)
    return sorted(out)


def category(rel):
    parts = rel.split('/')
    if len(parts) == 1:
        return '门户与首页'
    d = parts[0]
    if d in PERIODS:
        # 时期目录下非 12 个标准主题的页面 = SPECIALS 重大事件深度专题，单列一类；
        # 避免 song/jingkang.html 以「时期 · 宋朝」混进时期卷、成为 13 页的孤例。
        if parts[-1] not in TOPIC_NAMES:
            return '重大事件深度专题'
        # 时期页统一归入一个朝代分类；主题名不丢，改由 entries() 并入关键词供检索。
        return '时期 · ' + PERIOD_NAMES[d]
    return {
        'atlas': '纵贯线索与工具', 'finance': '财经观察', 'growth': '人生成长指南',
        'health': '健康报告', 'notes': '我的笔记', 'ops': '运维', 'assets': '资源',
        'icons': '图标'
    }.get(d, d)


def title_of(rel):
    s = io.open(os.path.join(ROOT, rel), encoding='utf-8', errors='ignore').read()
    m = Meta(); m.feed(s)
    t = clean(m.h1) or clean(m.title)
    # 去掉标题里常见的站点后缀，只保留页面自身标题
    t = re.sub(r'\s*[-|]\s*全史通.*$', '', t)
    t = re.sub(r'\s*[-|]\s*飞飞的知识库.*$', '', t)
    return t or rel


def entries():
    out = []
    for rel in html_files():
        assert os.path.isfile(os.path.join(ROOT, rel)), rel
        t = title_of(rel)
        c = category(rel)
        parts = rel.split('/')
        topic = TOPIC_NAMES.get(parts[-1], '') if len(parts) > 1 else ''
        # 关键词只由页面自身标题、分类、路径对应的主题名、路径组成，不另造词
        k = ' '.join(x for x in [t, c, topic, rel.replace('/', ' ').replace('.html', '')] if x)
        out.append({'t': t, 'u': rel, 'c': c, 'k': k})
    return out


def write_site_index(ents):
    js = ('/* site-index.js — 由 ops/gen_full_index.py 生成，勿手改。'
          '标题取自各页 <h1>/<title>，零编造。 */\n'
          'window.KB_INDEX = ' + json.dumps(ents, ensure_ascii=False, indent=0) + ';\n')
    io.open(os.path.join(ROOT, 'site-index.js'), 'w', encoding='utf-8', newline='\n').write(js)
    return len(js)


def table(rows):
    b = '\n'.join('<tr><td><a href="%s">%s</a></td><td>%s</td></tr>' % (u, t, c)
                  for t, u, c in rows)
    return ('        <div class="comparison-table">\n        <table>\n'
            '<thead><tr><th>页面</th><th>分类</th></tr></thead>\n<tbody>\n%s\n</tbody></table>\n        </div>' % b)


def write_full_index(ents):
    groups = {}
    for e in ents:
        groups.setdefault(e['c'], []).append(e)
    order = {c: i for i, c in enumerate(sorted(groups.keys()))}
    # 时期组按时间线顺序排，其余按字典序
    def key(c):
        if c.startswith('时期 · '):
            nm = c.split(' · ')[1]
            for i, pid in enumerate(PERIODS):
                if PERIOD_NAMES[pid] == nm: return (0, i, c)
            return (0, 99, c)
        return (1, order[c], c)
    secs = []
    toc_period, toc_other = [], []
    for i, c in enumerate(sorted(groups.keys(), key=key), 1):
        rows = []
        for e in sorted(groups[c], key=lambda x: x['u']):
            # atlas/full-index.html 位于 atlas/ 下，链接统一加 ../
            u = '../' + e['u'] if not e['u'].startswith('atlas/') else e['u'].split('/', 1)[1]
            assert os.path.isfile(os.path.join(ROOT, 'atlas', u)) or os.path.isfile(os.path.join(ROOT, e['u'])), u
            rows.append((e['t'], u, e['c']))
        # 一级分卷：每卷一个 h2 + 二级紧凑表格；页首目录用卷内锚点直达
        anchor = 'vol-%02d' % i
        link = '<a href="#%s">%s（%d）</a>' % (anchor, c, len(rows))
        (toc_period if c.startswith('时期 · ') else toc_other).append(link)
        secs.append('    <div class="section" id="%s">\n        <h2>%s（%d 页）</h2>\n%s\n    </div>' % (anchor, c, len(rows), table(rows)))
    toc_html = ('<div class="kbindex-toc">\n'
                '            <p><strong>15 个时期分卷（每卷 12 页）：</strong><br>%s</p>\n'
                '            <p><strong>非时期类目：</strong><br>%s</p>\n'
                '        </div>' % ('　·　'.join(toc_period), '　·　'.join(toc_other)))
    body = '\n'.join(secs)
    html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, maximum-scale=5.0, user-scalable=yes">
<title>全站索引 - 全史通 | 飞飞的知识库</title>
<link rel="stylesheet" href="../common.css">
<link rel="stylesheet" href="styles.css">
<style>
.kbindex-toc a{display:inline-block;padding:3px 9px;margin:3px 4px 3px 0;border:1px solid var(--border-color,#ddd);border-radius:6px;text-decoration:none;font-size:0.88em;line-height:1.5}
.kbindex-toc a:hover,.kbindex-toc a:focus{background:var(--bg-elevated,#f6f6f6)}
.kbindex-toc p{margin:8px 0;line-height:1.9}
</style>
</head>
<body>
<div class="progress-bar" id="progressBar"></div>
<nav class="nav">
    <a href="index.html" class="logo">🧵 纵贯线索</a>
    <button class="nav-toggle" aria-label="菜单">☰</button>
    <div>
        <a href="index.html">线索总览</a>
        <a href="full-index.html" class="active">全站索引</a>
        <a href="../search.html">全站检索</a>
        <a href="../quanshitong.html">全史通门户</a>
        <a href="../index.html">知识库首页</a>
    </div>
</nav>
<div class="container">
    <div class="header">
        <div class="breadcrumb">
            <a href="../index.html">网站首页</a> &gt; <a href="../quanshitong.html">全史通</a> &gt; <a href="index.html">纵贯线索</a> &gt; 全站索引
        </div>
        <h1>📇 全站索引：一处找齐所有页面</h1>
        <p style="color: var(--text-gray); font-style: italic;">由 ops/gen_full_index.py 程序化提取，标题取自各页自身 &lt;h1&gt; / &lt;title&gt;，零编造</p>
        <div style="margin-top:10px;color:var(--text-gray);font-size:0.9em;">🕰️ 共 __PAGES__ 页 / __CATS__ 个分类　｜　想按关键词找，请用 <a href="../search.html">全站检索</a></div>
    </div>
    <div class="section">
        <h2>📌 怎么读这一页</h2>
        <div class="definition-box">
            <h4>📝 规模变大之后，入口反而要更少</h4>
            <p>站点已有 15 个时期、6 条思想与信仰线、术语词典与深度专题。
            索引页按<strong>时期分卷</strong>把全部页面一次列出：一级按朝代 / 类目分卷，
            二级在卷内用紧凑表格列各页，每一条都回链真实文件；检索页负责按关键词直达。
            两者入口都收在
            <a href="../quanshitong.html#atlas-nav">全史通门户的统一导航区</a>，不另造第二套导航。</p>
        </div>
    </div>
    <div class="section" id="kb-toc">
        <div class="definition-box">
            <h4>🗂️ 分卷目录 · 点标题直达本页对应卷</h4>
__TOC__
        </div>
    </div>
__BODY__
    <div class="section">
        <h2>🔗 接着读</h2>
        <div class="definition-box">
            <h4>回到三层结构</h4>
            <p><a href="index.html">→ 纵贯线索总览</a>　·　<a href="thread-patronage.html">→ 思想与信仰总表</a>　·　<a href="glossary.html">→ 术语词典</a>　·　<a href="../search.html">→ 全站检索</a>　·　<a href="../quanshitong.html">→ 全史通门户</a></p>
        </div>
    </div>
    <footer style="text-align:center;padding:30px 0;color:var(--text-gray);font-size:0.85em;">
        飞飞的知识库 · 全史通　｜　索引由生成器维护，新增页面后重跑 ops/gen_full_index.py
    </footer>
</div>
<script src="../common.js"></script>
</body>
</html>'''
    # 用命名占位符替换，避免模板里出现裸 % 与 %-格式化冲突
    html = (html.replace('__PAGES__', str(len(ents)))
                .replace('__CATS__', str(len(groups)))
                .replace('__TOC__', toc_html)
                .replace('__BODY__', body))
    io.open(os.path.join(ROOT, 'atlas', 'full-index.html'), 'w', encoding='utf-8', newline='\n').write(html)
    return len(html), len(groups)


def write_search():
    """search.html 每次由固定模板生成 => 幂等；交互代码内置，无外部 CDN 依赖。

    模板里的 <h1>/<title> 保持恒定，避免生成器扫描到本页自身时发生自引用抖动。
    """
    path = os.path.join(ROOT, 'search.html')
    html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, maximum-scale=5.0, user-scalable=yes">
<title>全站检索 - 全史通 | 飞飞的知识库</title>
<link rel="stylesheet" href="common.css">
<style>
.kbsearch-wrap{max-width:860px;margin:0 auto}
.kbsearch-box{display:flex;gap:10px;align-items:stretch;flex-wrap:wrap}
.kbsearch-input{flex:1 1 240px;min-width:0;padding:14px 16px;font-size:1.05em;border:2px solid var(--border-color,#ddd);border-radius:10px;background:var(--bg-elevated,#fff);color:var(--text-primary,#222);box-sizing:border-box}
.kbsearch-input:focus{outline:none;border-color:var(--accent,#c9a227)}
.kbsearch-btn{flex:0 0 auto;padding:14px 22px;border:none;border-radius:10px;background:var(--accent,#c9a227);color:#fff;font-size:1em;cursor:pointer}
.kbsearch-btn:active{opacity:.85}
.kbsearch-meta{color:var(--text-gray,#888);font-size:0.9em;margin:14px 0 22px;line-height:1.6}
.kbsearch-group{margin:24px 0}
.kbsearch-group h3{font-size:1.05em;margin:0 0 10px;padding-bottom:6px;border-bottom:1px solid var(--border-color,#ddd)}
.kbsearch-item{display:block;padding:9px 12px;border-radius:8px;text-decoration:none;color:var(--text-primary,#222);overflow-wrap:anywhere;word-break:break-word}
.kbsearch-item:hover,.kbsearch-item:focus{background:var(--bg-elevated,#f6f6f6)}
.kbsearch-item small{color:var(--text-gray,#888);margin-left:8px;font-size:0.82em;overflow-wrap:anywhere}
.kbsearch-empty{padding:30px;text-align:center;color:var(--text-gray,#888);line-height:1.7}
.kbsearch-empty a{color:var(--accent,#c9a227)}
@media (max-width:600px){
  .kbsearch-input{flex:1 1 100%;font-size:1em}
  .kbsearch-btn{flex:1 1 100%;padding:12px}
  .kbsearch-item small{display:block;margin:4px 0 0}
  .kbsearch-group{margin:18px 0}
}
</style>
</head>
<body>
<div class="progress-bar" id="progressBar"></div>
<nav class="nav">
    <a href="index.html" class="logo">🔍 全站检索</a>
    <button class="nav-toggle" aria-label="菜单">☰</button>
    <div>
        <a href="quanshitong.html">全史通门户</a>
        <a href="atlas/full-index.html">全站索引</a>
        <a href="atlas/index.html">纵贯线索</a>
        <a href="index.html">知识库首页</a>
    </div>
</nav>
<div class="container">
    <div class="header">
        <div class="breadcrumb">
            <a href="index.html">网站首页</a> &gt; <a href="quanshitong.html">全史通</a> &gt; 全站检索
        </div>
        <h1>🔍 全站检索</h1>
        <p style="color: var(--text-gray); font-style: italic;">纯前端检索 · 索引由 ops/gen_full_index.py 生成，标题取自各页自身，零编造</p>
    </div>
    <div class="section kbsearch-wrap">
        <div class="kbsearch-box">
            <input id="q" class="kbsearch-input" type="search" placeholder="输入关键词，如：摊丁入亩 / 佛教 / 先秦 / 物价" autocomplete="off" aria-label="检索关键词">
            <button id="go" class="kbsearch-btn" type="button">检索</button>
        </div>
        <div id="meta" class="kbsearch-meta" aria-live="polite">按 / 或 Ctrl+K 聚焦输入框；多个关键词用空格分隔（同时命中）。</div>
        <div id="out" aria-live="polite"></div>
        <noscript><div class="kbsearch-empty">检索需要 JavaScript；也可以去 <a href="atlas/full-index.html">全站索引</a> 按分类翻查。</div></noscript>
    </div>
    <div class="section">
        <h2>📌 检索范围与口径</h2>
        <div class="definition-box">
            <h4>📝 为什么敢说零编造</h4>
            <p>索引数据 <code>site-index.js</code> 由生成器扫描站内全部 HTML 得到，
            每条记录的标题取自该页 <code>&lt;h1&gt;</code> 或 <code>&lt;title&gt;</code>，
            关键词只由标题、分类与路径组成，<strong>不另写文案、不臆造标签</strong>。
            本页不依赖任何外部 CDN，离线也能查；新增页面后重跑生成器即可，检索与
            <a href="atlas/full-index.html">全站索引</a> 同步更新。</p>
        </div>
    </div>
    <footer style="text-align:center;padding:30px 0;color:var(--text-gray);font-size:0.85em;">
        飞飞的知识库 · 全史通　｜　入口统一收在门户导航区
    </footer>
</div>
<script src="site-index.js"></script>
<script src="common.js"></script>
<script>
(function(){
    'use strict';
    var data = window.KB_INDEX || [];
    var q = document.getElementById('q'), out = document.getElementById('out'), meta = document.getElementById('meta');
    function esc(s){return String(s == null ? '' : s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
    function search(){
        var raw = q.value.trim();
        if(!raw){
            out.innerHTML='<div class="kbsearch-empty">输入关键词开始检索；也可以去 <a href="atlas/full-index.html">全站索引</a> 按分类翻查。</div>';
            meta.textContent='共 '+data.length+' 个页面待检索。按 / 或 Ctrl+K 聚焦输入框。';
            return;
        }
        var words = raw.toLowerCase().split(/\s+/);
        var hits = data.filter(function(e){
            var hay = (e.t+' '+e.c+' '+(e.k||e.u)).toLowerCase();
            return words.every(function(w){return hay.indexOf(w)>=0;});
        });
        meta.textContent = '命中 '+hits.length+' 页 / 共 '+data.length+' 页　·　关键词：'+raw;
        if(!hits.length){
            out.innerHTML='<div class="kbsearch-empty">没有匹配的页面，试试更短的词，或去 <a href="atlas/full-index.html">全站索引</a> 按分类翻。</div>';
            return;
        }
        var groups = {};
        hits.forEach(function(e){ (groups[e.c]=groups[e.c]||[]).push(e); });
        var html='';
        Object.keys(groups).sort().forEach(function(c){
            html += '<div class="kbsearch-group"><h3>'+esc(c)+'（'+groups[c].length+'）</h3>';
            groups[c].forEach(function(e){
                html += '<a class="kbsearch-item" href="'+esc(e.u)+'">'+esc(e.t)+'<small>'+esc(e.u)+'</small></a>';
            });
            html += '</div>';
        });
        out.innerHTML = html;
    }
    q.addEventListener('input', search);
    q.addEventListener('keydown', function(e){ if(e.key==='Enter'){ e.preventDefault(); search(); } });
    document.getElementById('go').addEventListener('click', search);
    document.addEventListener('keydown', function(e){
        var tag = e.target && e.target.tagName;
        if((e.key==='/' && tag!=='INPUT' && tag!=='TEXTAREA') ||
           (e.key==='k' && (e.ctrlKey||e.metaKey))){ e.preventDefault(); q.focus(); q.select(); }
    });
    search();
})();
</script>
</body>
</html>'''
    io.open(path, 'w', encoding='utf-8', newline='\n').write(html)
    return len(html)


def build():
    ents = entries()
    write_site_index(ents)
    _, ng = write_full_index(ents)
    write_search()
    nc = len(set(e['c'] for e in ents))
    b1 = os.path.getsize(os.path.join(ROOT, 'site-index.js'))
    b2 = os.path.getsize(os.path.join(ROOT, 'atlas', 'full-index.html'))
    b3 = os.path.getsize(os.path.join(ROOT, 'search.html'))
    print('  site-index.js         %6d B  %d 条 / %d 分类' % (b1, len(ents), nc))
    print('  atlas/full-index.html %6d B  %d 组' % (b2, ng))
    print('  search.html           %6d B  (模板生成，幂等)' % b3)
    print('>> 全站索引与检索数据已同步')


if __name__ == '__main__':
    build()
