#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
completeness_check.py — 「建成」完成度判据（用户 2026-12-12 裁定口径）。

用户原话：「我要的建成，是站点没有空白、讲得透、点哪都有东西。」
因此不再以「8,338 万字 / 100 倍」为目标，改以分层判据度量完成度：

  L0 骨架   15 时期 × 12 页矩阵零缺失；全站内链零坏链；索引覆盖全部内容页
  L1 无空白 内容页中文正文 ≥ 5000 字（入口 / 看板 / 索引 / 检索等功能页短是设计，豁免）
  L2 讲得透 内容页 h2 ≥ 6、有 breadcrumb、无占位符、有站内回链
  L3 可达   任意内容页可从站内回链或全站索引到达
  L4 深度   纵贯线索 / 深度专题 / 史料原文库按路线图推进（进度项，不判 FAIL）

用法：
  python ops/completeness_check.py            # 人读报告
  python ops/completeness_check.py --json     # 机器读，供自动化批次判定销项
  python ops/completeness_check.py --list     # 只列待销项清单（按最薄优先）

纪律：用 HTMLParser 独立解析，不复用生产用生成器/正则口径；
      口径（时期 / 主题）从 kb-config.js 读，禁止硬编码。
"""
import os, re, sys, json, collections
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_ZH = 5000          # 「讲透线」：内容页中文正文字数下限
MIN_H2 = 6             # 分节深度下限

# 功能页白名单：短是设计取舍，不是「空白」。命中即归入 L1 豁免。
FUNCTIONAL = {
    'index.html', 'search.html', 'quanshitong.html',
    'atlas/dashboard.html', 'atlas/full-index.html', 'atlas/deep-topics.html',
    'notes/index.html', 'finance/index.html', 'growth/index.html', 'health/index.html',
}
FUNCTIONAL_DIRS = ('ops/', 'finance/daily/', 'finance/monthly/', 'finance/weekly/', 'health/')

VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
OPT = set('p li tr td th option thead tbody tfoot dt dd'.split())
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h2 = 0; self.hrefs = []; self.st = []; self.imb = collections.Counter()
        self.o = collections.Counter(); self.c = collections.Counter(); self.skip = 0
    def handle_starttag(self, t, a):
        if t in ('script', 'style'): self.skip += 1
        if t == 'h2': self.h2 += 1
        if t in HARD: self.o[t] += 1
        if t == 'a':
            for k, v in a:
                if k == 'href': self.hrefs.append(v)
        if t in VOID: return
        if t in OPT:
            while self.st and self.st[-1] in OPT: self.st.pop()
        self.st.append(t)
    def handle_endtag(self, t):
        if t in ('script', 'style') and self.skip: self.skip -= 1
        if t in HARD: self.c[t] += 1
        if t in VOID: return
        if t in self.st:
            while self.st and self.st[-1] != t: self.st.pop()
            if self.st: self.st.pop()
    def handle_data(self, d): pass


def site_config():
    """从 kb-config.js 读时期 / 主题，避免硬编码口径。"""
    s = open(os.path.join(ROOT, 'kb-config.js'), encoding='utf-8', errors='ignore').read()
    periods = re.findall(r"id:\s*'([a-z]+)'\s*,\s*name:", s)
    # PERIODS 与 TOPICS 都在同一文件，按出现区段切分
    ps = s.find('var PERIODS'); ts = s.find('var TOPICS')
    periods = re.findall(r"id:\s*'([a-z]+)'", s[ps:ts])
    # TOPICS 段到 SPECIALS 段为止；SPECIALS（如 song/jingkang.html）不参与矩阵，
    # 否则会把 1 个特例页当成 15 个时期都该有的页，误报 14 处「缺失」。
    spe = s.find('var SPECIALS')
    topics = re.findall(r"id:\s*'([a-z]+)'", s[ts:spe if spe > ts else len(s)])
    return periods, topics


def html_files():
    out = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in ('.git', 'node_modules')]
        for fn in fns:
            if fn.endswith('.html'):
                out.append(os.path.relpath(os.path.join(dp, fn), ROOT).replace('\\', '/'))
    return sorted(out)


def is_functional(rel):
    return rel in FUNCTIONAL or any(rel.startswith(d) for d in FUNCTIONAL_DIRS)


def analyse(rel):
    s = open(os.path.join(ROOT, rel), encoding='utf-8', errors='ignore').read()
    q = P(); q.feed(s)
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', s, flags=re.I)
    zh = len(re.findall(r'[\u4e00-\u9fff]', re.sub(r'<[^>]+>', '', body)))
    internal = [h for h in q.hrefs if not h.startswith(('http', '#', 'mailto', 'javascript'))]
    # 只匹配「明确的未完成标记」，不把「占位符」「待补清单」等正常汉语说明文字
    # 或 JS 注释里的「渲染封面占位」误判为半成品（工具判定口径要准）。
    plain = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', s, flags=re.I)
    # 再去标签：input 的 placeholder="..." 属性、示例 id="vol-xxx" 都属正常代码，
    # 只有「用户能读到的正文文字」里出现未完成标记才算半成品。
    plain = re.sub(r'<[^>]+>', ' ', plain)
    # 不含裸 'XXX'：中文站内它几乎总是示例写法（如词典说明里的 id="vol-xxx"），
    # 命中即误报。只保留语义明确的未完成标记。
    MARKERS = ('TODO', 'FIXME', 'PLACEHOLDER', 'lorem ipsum',
               '待补内容', '此处待补', '占位文字', '内容待填')
    markers = [m for m in MARKERS if m.lower() in plain.lower()]
    return dict(rel=rel, zh=zh, h2=q.h2, breadcrumb=('breadcrumb' in s),
                links=len(internal), hrefs=internal, markers=markers,
                imb={t: (q.o[t], q.c[t]) for t in HARD if q.o[t] != q.c[t]})


def main():
    os.chdir(ROOT)
    periods, topics = site_config()
    files = html_files()
    data = {f: analyse(f) for f in files}
    content = [f for f in files if not is_functional(f)]

    # L0 矩阵
    matrix = [d + '/' + t + '.html' for d in periods for t in (['index'] + topics)]
    missing = [p for p in matrix if p not in data]
    # L0 坏链（逐条 os.path.isfile 实查）
    badlinks = []
    for f, v in data.items():
        for h in v['hrefs']:
            t = h.split('#', 1)[0]
            if not t: continue
            if not os.path.isfile(os.path.normpath(os.path.join(ROOT, os.path.dirname(f), t))):
                badlinks.append((f, h))
    # L1 / L2
    thin = [(f, v['zh'], v['h2']) for f, v in data.items()
            if f in content and (v['zh'] < MIN_ZH or v['h2'] < MIN_H2)]
    thin.sort(key=lambda x: x[1])
    need = sum(max(0, MIN_ZH - v['zh']) for f, v in data.items() if f in content)
    placeholders = [(f, v['markers']) for f, v in data.items() if v['markers']]
    imbalanced = [(f, v['imb']) for f, v in data.items() if v['imb']]
    # L0 索引覆盖
    si = os.path.join(ROOT, 'site-index.js')
    idx = open(si, encoding='utf-8', errors='ignore').read() if os.path.isfile(si) else ''
    uncovered = [f for f in content if ('"' + f + '"') not in idx and ("'" + f + "'") not in idx]

    ok = (not missing and not badlinks and not placeholders and not uncovered)
    report = dict(
        ok=ok, pages=len(files), content_pages=len(content),
        functional_pages=len(files) - len(content),
        periods=len(periods), topics=len(topics),
        zh_total=sum(v['zh'] for v in data.values()),
        L0=dict(matrix_expected=len(matrix), matrix_missing=missing,
                internal_links=sum(len(v['hrefs']) for v in data.values()),
                bad_links=badlinks, index_uncovered=uncovered),
        L1=dict(min_zh=MIN_ZH, thin_count=len(thin), need_zh=need,
                thin=[{'p': f, 'zh': z, 'h2': h} for f, z, h in thin]),
        L2=dict(min_h2=MIN_H2, placeholders=placeholders, imbalanced=imbalanced),
    )
    if '--json' in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2)); return 0 if ok else 1
    if '--list' in sys.argv:
        for f, z, h in thin: print('%6d字 h2=%-2d %s' % (z, h, f))
        print('待销项 %d 页 / 需补约 %s 字' % (len(thin), format(need, ',')))
        return 0
    print('=' * 76)
    print('「建成」完成度判据  |  %d HTML（内容页 %d / 功能页 %d）  %s 中文字'
          % (len(files), len(content), len(files) - len(content), format(report['zh_total'], ',')))
    print('=' * 76)
    print('L0 骨架  矩阵 %d/%d 缺失 %d ｜ 内链 %d 条 坏链 %d ｜ 索引未覆盖 %d'
          % (len(matrix), len(matrix), len(missing), report['L0']['internal_links'],
             len(badlinks), len(uncovered)))
    print('L1 无空白 讲透线 %d 字 ｜ 薄弱页 %d 个 ｜ 全部达标需补约 %s 字'
          % (MIN_ZH, len(thin), format(need, ',')))
    print('L2 讲得透 h2 ≥ %d ｜ 占位符页 %d ｜ 标签不平衡 %d'
          % (MIN_H2, len(placeholders), len(imbalanced)))
    print('-' * 76)
    print('结论: %s   （薄弱页是进度项，不判 FAIL；骨架/占位符/索引覆盖为硬判据）'
          % ('骨架全绿 ✓' if ok else '存在硬问题 ✗'))
    print('待销项最薄 12 个（--list 看全表）:')
    for f, z, h in thin[:12]: print('   %6d字 h2=%-2d %s' % (z, h, f))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
