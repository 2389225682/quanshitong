# -*- coding: utf-8 -*-
"""
全史通 · 建成销项第 9 批（U22）：史料原文库·续编三（正史 / 法律原文选读 + 白话串讲 + 逐条回链）
============================================================================
背景（2026-12-12 用户裁定）：建成 = 站点没有空白、讲得透、点哪都有东西。
U14~U17 四批均为「站内原文重组 + 导航矩阵」，need_zh 下降但知识密度不涨；
沿用 U19、U20、U21 换轨后的机制：**把结论背后的一手史料原文摆上页面** —— 每条含
  ① 原文（逐字录自公开可核验底本：维基文库《元史》《宋史》《新唐书》
     《三国志》《史记》《汉书》《魏书》《隋书》《南齐书》《洛阳伽蓝记》
     《颜氏家训》《中华民国临时约法》《训政时期约法》《中华民国约法》
     《中华民国宪法》点校本 / 录文，繁体原文照录）；
  ② 出处（书名 · 卷次 · 篇名）与史料层级（A 正史 / 当时公布的法律原文 /
     一手文献非正史）；
  ③ 白话串讲（本页作者据原文所作解读，不增添原文之外的数字与情节）；
  ④ 接着读（指向本站相关主题页，逐条 os.path.isfile 实查）。

零编造铁律（逐条可核）：
  1) 原文一字不改：底本落盘在 u18/src/ 与 u20/src/，由独立核验脚本
     u22/verify_sources4.py 把每条原文与底本逐字比对（仅做繁→简字形转换）。
  2) 显示用简体 = zhconv 对原文做字形转换的结果，引擎不手改一个字。
  3) 串讲只用原文已有的信息 + 本页既有叙述；不写统计数字、不造引文；
     涉及学界分歧处并列说法并标「有争议」。
  4) 不改 kb-config.js；不写「N 个时期 / N 座孤岛」式写死口径数字。
  5) 幂等：<!-- SOURCE-READER-4:START/END --> 包裹，重跑哈希一致（与 U19、U20、U21 标记区分）。

用法:
    python ops/gen_source_reader3.py           # 写盘（本批 12 页）
    python ops/gen_source_reader3.py --dry     # 只算不写
    python ops/gen_source_reader3.py qin/tax.html ...
"""
import os, re, sys, html
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- SOURCE-READER-4:START -->'
END = '<!-- SOURCE-READER-4:END -->'
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')
PLACEHOLDER_WORDS = ('TODO', 'FIXME', 'PLACEHOLDER', 'lorem', 'Lorem', '待补内容', '此处待补',
                     '占位文字', '内容待填', 'controversial', 'exclusivity', 'anthropology',
                     '占位文本', 'XX占位', '待填占位')
RELATIVE = ('其他', '前 ', '前面', '第 ', '余', '另', '换了', '后 ')
SENTINEL = re.compile(r'\d+\s*个(?:历史)?时期|\d+\s*座孤岛')

try:
    from zhconv import convert as _zhconv
except Exception:                                     # pragma: no cover
    def _zhconv(s, _to='zh-cn'):
        return s


def esc(t):
    return html.escape(t, quote=True)


def zh(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


def simp(t):
    """仅做繁→简字形转换；不做任何措辞替换。"""
    return _zhconv(t, 'zh-cn')


def prefix(rel):
    return '../' * rel.count('/')


# ---------------------------------------------------------------- 渲染
def render_block(rel, d, periods):
    pre = prefix(rel)
    b = [START]
    b.append('<div class="section" id="source-reader-4" style="margin-top:44px">')
    b.append('<h2>📜 史料原文库·续编三：这一页的结论，原文到底怎么写</h2>')
    b.append('<p>%s</p>' % esc(d['intro']))
    b.append('<div class="warning-box"><h4>🧭 先立读原文的几条规矩</h4><ul>')
    for r in d['rules']:
        b.append('<li>%s</li>' % esc(r))
    b.append('</ul></div>')

    for g in d['groups']:
        b.append('<h2>%s</h2>' % esc(g['h2']))
        if g.get('lead'):
            b.append('<p>%s</p>' % esc(g['lead']))
        for e in g['entries']:
            b.append('<div class="definition-box">')
            b.append('<h4>%s</h4>' % esc(e['h4']))
            for q in e['q']:
                b.append('<p style="font-family:\'Noto Serif SC\',serif;line-height:2;'
                         'padding:10px 16px;margin:10px 0;background:rgba(0,0,0,0.035);'
                         'border-left:4px solid var(--accent,#8a6d3b);">「%s」</p>'
                         % esc(simp(q)))
            b.append('<p style="font-size:0.92em;color:var(--text-gray,#777);">'
                     '<strong>出处</strong>：%s　｜　<strong>层级</strong>：%s　｜　'
                     '<strong>核对</strong>：与公开底本逐字一致（仅繁转简）</p>'
                     % (esc(e['cite']), esc(e['layer'])))
            b.append('<p><strong>白话串讲</strong>：%s</p>' % esc(e['gloss']))
            b.append('<p><strong>接着读</strong>：%s</p>' % ' ｜ '.join(
                '<a href="%s%s">%s</a>' % (pre, href, esc(label)) for href, label in e['links']))
            b.append('</div>')
        if g.get('note'):
            b.append('<p>%s</p>' % esc(g['note']))

    # 原文 × 本页
    b.append('<h2>🧩 原文 × 本页：几处可以互相印证</h2>')
    b.append('<ul>')
    for x in d['synth']:
        b.append('<li>%s</li>' % esc(x))
    b.append('</ul>')

    # 边界与争议
    b.append('<h2>⚠️ 原文没说的，别替它说：取材边界与争议</h2>')
    b.append('<ul>')
    for x in d['bounds']:
        b.append('<li>%s</li>' % esc(x))
    b.append('</ul>')

    # 关键词回链表
    b.append('<h2>🧭 原文关键词 · 站内逐条回链</h2>')
    b.append('<p>下表左栏是原文里的说法，右栏是站内可以接着读的页面，逐条列出、都来自本期矩阵，'
             '点开即可对照。</p>')
    b.append('<div class="comparison-table"><table>')
    b.append('<thead><tr><th>原文里的说法</th><th>站内去哪看</th><th>一句话提示</th></tr></thead><tbody>')
    for kw, links, tip in d['table']:
        cell = ' ｜ '.join('<a href="%s%s">%s</a>' % (pre, h, esc(l)) for h, l in links)
        b.append('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % (esc(kw), cell, esc(tip)))
    b.append('</tbody></table></div>')

    # 用法
    b.append('<h2>✅ 这一节怎么用</h2>')
    b.append('<p>%s</p>' % esc(d['outro']))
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
        m = SENTINEL.search(ln)
        assert not m, '区块含裸口径数字: %s | %s' % (m.group(0), ln[:80])
    for w in PLACEHOLDER_WORDS:
        assert w not in block, '区块含占位符词: ' + w
    base = os.path.dirname(rel)
    for h in re.findall(r'href="([^"]+)"', block):
        if h.startswith(('http://', 'https://', '#', 'javascript:', 'mailto:')):
            continue
        pth = os.path.normpath(os.path.join(ROOT, base, h.split('#')[0].split('?')[0]))
        assert os.path.isfile(pth), '坏链: %s -> %s' % (rel, h)
    return p.o['h2']


# ---------------------------------------------------------------- 注入
def inject_text(s, block):
    if START in s and END in s:
        return re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, s, flags=re.S)
    at = s.find('<footer')
    assert at > 0, '找不到 <footer 插入点'
    line_start = s.rfind('\n', 0, at) + 1
    nl = '\r\n' if '\r\n' in s else '\n'
    return s[:line_start] + block + nl + s[line_start:]


def periods():
    """从 kb-config.js 单一真源读时期清单（只读，不改该文件）。"""
    s = open(os.path.join(ROOT, 'kb-config.js'), encoding='utf-8', errors='ignore').read()
    ps, ts = s.find('var PERIODS'), s.find('var TOPICS')
    return re.findall(r"id:\s*'([a-z]+)'", s[ps:ts])


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from source_reader_corpus4 import DATA
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    targets = args if args else list(DATA.keys())
    plist = periods()
    print('本批 %d 页｜%s' % (len(targets), 'DRY（只算不写）' if dry else '写盘'))
    print('-' * 96)
    ok = True
    for rel in targets:
        raw = open(os.path.join(ROOT, rel), 'rb').read()
        s = raw.decode('utf-8')
        block = render_block(rel, DATA[rel], periods)
        if '\r\n' in s:
            block = block.replace('\n', '\r\n')
        cand = inject_text(s, block)
        addh2 = selfcheck(block, rel)
        body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
        nzh = zh(re.sub(r'<[^>]+>', '', body))
        nh2 = len(re.findall(r'<h2\b', cand, re.I))
        flag = 'OK' if (nzh >= 5200 and nh2 >= 6 and 'breadcrumb' in cand) else 'FAIL'
        if flag == 'FAIL':
            ok = False
        if not dry:
            open(os.path.join(ROOT, rel), 'wb').write(cand.encode('utf-8'))
        print('  %-26s %6d→%6dB  注入后 zh=%5d h2=%2d（新区块 %d 个 h2）  %s'
              % (rel, len(raw), len(cand.encode('utf-8')), nzh, nh2, addh2, flag))
    print('-' * 96)
    print('每页：原文若干条（逐字录自底本）+ 出处/层级 + 白话串讲 + 逐条回链；幂等标记 SOURCE-READER-4。')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
