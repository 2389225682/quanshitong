# -*- coding: utf-8 -*-
"""
全史通 · 建成销项第 10 批（U23）：跨页深度叙述 · 站内原文纵贯脉络 + 同期互证
============================================================================
背景（2026-12-12 用户裁定）：建成 = 站点没有空白、讲得透、点哪都有东西。
U14~U18 为站内原文重组 / 导航矩阵，U19~U22 为外部底本逐条原文（条目式）；
本批换第 10 套机制：**跨页深度叙述** —— 把站内散落各页的原文按「同主题跨期纵贯」
与「同期互证」接成一条可走的线，中间由作者评述连接，每条事实文字逐字取自站内
原文并逐条回链来源页；不再堆条目，也不再引外部底本。

零编造铁律（逐条可核）：
  1) 事实文字 = 站内既有页面原生正文的逐字摘录，由 u23/build_deep_corpus.py 从
     全站自动抽取并反查来源页（独立核验 u23/verify_excerpts.py 再复算一遍）；
  2) 作者评述只做阅读顺序 / 逻辑连接 / 边界说明，不添数字、年份、人名与引文；
  3) 抽取前剥掉历史上所有 *:START/END 注入区块，杜绝自指抖动；
  4) 回链一律 ../<period>/<topic>.html，口径从 kb-config.js 读，不改该文件；
  5) 幂等：<!-- DEEP-READ:START/END --> 包裹，重跑哈希一致（与历史 9 批标记区分）。

用法:
    python ops/gen_deep_read.py            # 写盘（本批 12 页）
    python ops/gen_deep_read.py --dry      # 只算不写
    python ops/gen_deep_read.py <文件>...   # 指定页
"""
import os, re, sys, html
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- DEEP-READ:START -->'
END = '<!-- DEEP-READ:END -->'
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')
PLACEHOLDER_WORDS = ('TODO', 'FIXME', 'PLACEHOLDER', 'lorem', 'Lorem', '待补内容', '此处待补',
                     '占位文字', '内容待填', 'controversial', 'exclusivity', 'anthropology',
                     '占位文本', 'XX占位', '待填占位')
RELATIVE = ('其他', '前 ', '前面', '第 ', '余', '另', '换了', '后 ')
SENTINEL = re.compile(r'\d+\s*个(?:历史)?时期|\d+\s*座孤岛')


def esc(t):
    return html.escape(t, quote=True)


def zh(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


def config():
    s = open(os.path.join(ROOT, 'kb-config.js'), encoding='utf-8', errors='ignore').read()
    ps, ts, spe = s.find('var PERIODS'), s.find('var TOPICS'), s.find('var SPECIALS')
    periods = re.findall(r"id:\s*'([a-z]+)'", s[ps:ts])
    topics = re.findall(r"id:\s*'([a-z]+)'", s[ts:spe if spe > ts else len(s)])
    names = dict(re.findall(r"id:\s*'([a-z]+)'\s*,\s*name:\s*'([^']+)'", s))
    return periods, topics, names


TOPIC_CN = {
 'institution': '官制', 'military': '军政', 'tax': '赋税', 'law': '法律',
 'life': '百姓生活', 'class': '社会阶层', 'foreign': '对外关系', 'price': '物价',
 'events': '大事记', 'figures': '人物', 'diary': '穿越日记', 'index': '门户',
}

# ---------------------------------------------------------------- 渲染
def render_block(rel, d, periods, topics, names):
    b = [START]
    b.append('<div class="section" id="deep-read" style="margin-top:44px">')
    b.append('<h2>🧭 跨页深读：把这一题接成一条可走的线</h2>')
    b.append('<p>%s</p>' % esc(d['intro']))
    b.append('<div class="tip-box"><h4>💡 先说清楚这一节是什么</h4><ul>')
    b.append('<li>下面引的每一段，都是站内另一页的原文，照原样摆出，点标题即可回到那一页。</li>')
    b.append('<li>串讲只负责把材料接起来、说明能读什么与不能读什么，不替原文补情节。</li>')
    b.append('<li>并置不等于结论；要核实任何一句，请顺着回链回原页看上下文。</li>')
    b.append('</ul></div>')

    for sec in d['sections']:
        b.append('<h2>%s</h2>' % esc(sec['h2']))
        b.append('<p>%s</p>' % esc(sec['lead']))
        for it in sec['items']:
            href = '../' + it['src']
            b.append('<div class="definition-box">')
            b.append('<h4>%s · <a href="%s">打开来源页 →</a></h4>'
                     % (esc(it['label']), esc(href)))
            b.append('<p style="font-family:\'Noto Serif SC\',serif;line-height:2;'
                     'padding:10px 16px;margin:10px 0;background:rgba(0,0,0,0.035);'
                     'border-left:4px solid var(--accent,#8a6d3b);">「%s」</p>'
                     % esc(it['text']))
            b.append('<p style="font-size:0.9em;color:var(--text-gray,#777);">'
                     '<strong>来源</strong>：逐字摘自 <a href="%s">%s</a> 正文（未改写）'
                     '　｜　<strong>核对</strong>：与该页原生正文一致</p>'
                     % (esc(href), esc(it['label'])))
            b.append('</div>')
        b.append('<p><strong>串讲</strong>：%s</p>' % esc(sec['read']))

    # 逐条回链：本期 × 全站矩阵
    b.append('<h2>🧭 逐条回链：按时期与主题点回全站</h2>')
    b.append('<p>下表把站内时期与主题一一列出，每一格都是一条真回链，点哪都有东西；'
             '想从本页跳去任意一页，从这里走即可。</p>')
    b.append('<div class="comparison-table"><table>')
    b.append('<thead><tr><th style="width:12%">时期</th><th>门户与主题（逐条回链）</th></tr></thead><tbody>')
    for p in periods:
        cells = ' ｜ '.join('<a href="../%s/%s.html">%s</a>'
                           % (p, t, esc(TOPIC_CN.get(t, t)))
                           for t in (['index'] + topics))
        b.append('<tr><td><strong><a href="../%s/index.html">%s</a></strong></td>'
                 '<td>%s</td></tr>' % (p, esc(names.get(p, p)), cells))
    b.append('</tbody></table></div>')

    b.append('<h2>⚠️ 取材边界与争议</h2>')
    b.append('<ul>')
    for x in d['bounds']:
        b.append('<li>%s</li>' % esc(x))
    b.append('</ul>')

    b.append('<h2>✅ 这一节怎么用</h2>')
    b.append('<p>%s</p>' % esc(d['usage']))
    b.append('</div>')
    b.append(END)
    return '\n'.join(b)


# ---------------------------------------------------------------- 自检
class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.o = {t: 0 for t in HARD}
        self.c = {t: 0 for t in HARD}

    def handle_starttag(self, t, a):
        if t in self.o:
            self.o[t] += 1

    def handle_endtag(self, t):
        if t in self.c:
            self.c[t] += 1


def selfcheck(block, rel):
    p = Balance()
    p.feed(block)
    imb = {t: (p.o[t], p.c[t]) for t in HARD if p.o[t] != p.c[t]}
    assert not imb, '区块标签不平衡 %s: %s' % (rel, imb)
    assert block.count(START) == 1 and block.count(END) == 1
    for ln in block.splitlines():
        if any(k in ln for k in RELATIVE):
            continue
        assert not SENTINEL.search(ln), '区块含裸口径数字: ' + ln[:80]
    for w in PLACEHOLDER_WORDS:
        assert w not in block, '区块含占位符词: ' + w
    base = os.path.dirname(rel)
    for h in re.findall(r'href="([^"]+)"', block):
        if h.startswith(('http://', 'https://', '#', 'javascript:', 'mailto:')):
            continue
        pth = os.path.normpath(os.path.join(ROOT, base, h.split('#')[0].split('?')[0]))
        assert os.path.isfile(pth), '坏链: %s -> %s' % (rel, h)
    return p.o['h2']


def inject_text(s, block):
    if START in s and END in s:
        return re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, s, flags=re.S)
    at = s.find('<footer')
    if at < 0:
        at = s.find('<button class="back-to-top"')
    assert at > 0, '找不到插入点'
    line_start = s.rfind('\n', 0, at) + 1
    nl = '\r\n' if '\r\n' in s else '\n'
    return s[:line_start] + block + nl + s[line_start:]


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from deep_read_corpus import DATA
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    targets = args if args else list(DATA.keys())
    periods, topics, names = config()
    print('本批 %d 页｜%s' % (len(targets), 'DRY（只算不写）' if dry else '写盘'))
    print('-' * 96)
    ok = True
    for rel in targets:
        raw = open(os.path.join(ROOT, rel), 'rb').read()
        s = raw.decode('utf-8')
        block = render_block(rel, DATA[rel], periods, topics, names)
        if '\r\n' in s:
            block = block.replace('\n', '\r\n')
        cand = inject_text(s, block)
        addh2 = selfcheck(block, rel)
        body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
        nzh = zh(re.sub(r'<[^>]+>', '', body))
        nh2 = len(re.findall(r'<h2\b', cand, re.I))
        flag = 'OK' if (nzh >= 5000 and nh2 >= 6 and 'breadcrumb' in cand) else 'FAIL'
        if flag == 'FAIL':
            ok = False
        if not dry:
            open(os.path.join(ROOT, rel), 'wb').write(cand.encode('utf-8'))
        print('  %-26s %6d→%6dB  注入后 zh=%5d h2=%2d（新区块 %d 个 h2）  %s'
              % (rel, len(raw), len(cand.encode('utf-8')), nzh, nh2, addh2, flag))
    print('-' * 96)
    print('每页：站内原文逐字摘录 + 逐条回链 + 作者串讲 + 全站矩阵；幂等标记 DEEP-READ。')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
