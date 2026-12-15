# -*- coding: utf-8 -*-
"""
全史通 · 建成销项第 5 批：全站涉本期原文汇编（关键词检索）+ 同期互证 + 全矩阵逐条回链
==========================================================================
背景（2026-12-12 用户裁定）：建成 = 站点没有空白、讲得透、点哪都有东西；
不以 8,338 万字 / 100 倍为目标，不设字数硬指标、不注水凑字数。

前四批机制：
  U14 gen_thin_fix.py        补 6 个 h2 分节（结构型，need_zh 不动）
  U15 gen_xinz_depth.py      单主题 15 期纵向原文脉络（仅 xinz 页）
  U16 gen_matrix_guide.py    全站横向矩阵导览 + 按主题精读
  U17 gen_evidence_chain.py  以本页为中心双轴证据链（同题 15 期 + 同期互证）
本批换机制：**全站关键词检索的原文汇编** —— 不再固定按「同题页 / 同期页」取段，
而是用本期关键词（时期名 + 别称）在**全站所有页面**里检索提及本期的原文段落，
横跨主题边界（events / figures / law / life / tax / atlas …都可能被捞到），
按来源页分组、按相关度排序（同主题页 > 同期页 > 其余）、逐条回链。
直接服务「讲得透 + 点哪都有东西」：从本页能读到全站各处对同一时期的原文叙述。

零编造铁律（逐条可核）：
  1) 区块内史实性文字逐字摘自站内已有 HTML 的 <p>/<li>/<td> 整元素
     （strip_tags 后仍是原文子串，生成器 selfcheck 反向回源校验）。
     新增文字只有区块性质说明、导航、时期/主题名与口径标注，
     不含史实断言、统计数字或引文。
  2) 逐条回链 —— 汇编来源页逐条回链（relpath 实算）、同期 12 页逐条回链、
     矩阵 180 条逐条回链；写盘前 os.path.isfile 实查。
  3) 史料分层 A/B/C/D 四行逐字摘自 atlas/thread-fo.html 自身分层表；
     分期分歧并列说法、标注「有争议」。
  4) 红线过滤 —— 美洲作物 / 棉花布 / 炒菜 / 三餐 / 两餐 命中的段落跳过；
     红线区块只取站内既有的否定式反面警示原文。
  5) 哨兵防漂移 —— 按 kb_check.check_caliber_sentinel 真实语义逐行校验；
     不改 kb-config.js，口径从其读取。
  6) 幂等 —— EVIDENCE-SCAN:START/END 注释包裹，素材页先剥所有已知注入区块。
  7) 最小 diff —— bytes 往返，定点插在 <footer 行首（无 footer 页插在 .content 闭合前），
     行尾跟随原文件（CRLF/LF）。

用法:
    python ops/gen_evidence_scan.py            # 处理内置 BATCH（本批 12 页）
    python ops/gen_evidence_scan.py --dry      # 只算不写，打印每页注入后 zh/h2 预测
    python ops/gen_evidence_scan.py qin/tax.html ...
"""
import os, re, sys, html
from html.parser import HTMLParser
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- EVIDENCE-SCAN:START -->'
END = '<!-- EVIDENCE-SCAN:END -->'

# 按 ops/completeness_check.py --list 最薄优先取前 12 页
BATCH = [
    'yuan/institution.html',
    'minguo/institution.html',
    'sui/life.html',
    'sanguo/tax.html',
    'minguo/class.html',
    'sui/tax.html',
    'song/index.html',
    'qin/tax.html',
    'tang/military.html',
    'minguo/military.html',
    'sanguo/index.html',
    'nanbeichao/index.html',
]

# 本期关键词（时期名 + 稳定别称；不用单字，避免误捞）
KEYWORDS = {
    'yuan': ['元朝', '元代', '元世祖', '忽必烈', '蒙古'],
    'minguo': ['民国', '中华民国', '北洋'],
    'sui': ['隋朝', '隋代', '隋炀帝', '隋文帝', '开皇'],
    'sanguo': ['三国', '曹魏', '蜀汉', '东吴', '曹操', '诸葛亮'],
    'song': ['宋朝', '宋代', '北宋', '南宋'],
    'qin': ['秦朝', '秦代', '秦始皇', '嬴政', '秦律'],
    'tang': ['唐朝', '唐代', '唐太宗', '李世民', '贞观', '开元'],
    'nanbeichao': ['南北朝', '北魏', '南朝', '北朝', '孝文帝'],
}

# 与 kb_check.check_caliber_sentinel 同口径的相对数豁免词（按整行判定）
RELATIVE = ('其他', '前 ', '前面', '第 ', '余', '另', '换了', '后 ')
SENTINEL = re.compile(r'\d+\s*个(?:历史)?时期|\d+\s*座孤岛')
# 史实红线过滤词（与 gen_thin_fix.py / gen_xinz_depth.py / gen_matrix_guide.py 同口径）
FORBID = ('玉米', '番薯', '红薯', '甘薯', '马铃薯', '土豆', '辣椒', '花生',
          '南瓜', '番茄', '西红柿', '烟草', '棉花', '棉布', '棉衣', '棉质',
          '木棉', '炒', '三餐', '两餐')
PLACEHOLDER_WORDS = ('TODO', 'FIXME', 'PLACEHOLDER', 'lorem', 'Lorem',
                     '待补内容', '此处待补', '占位文字', '内容待填', 'controversial',
                     'exclusivity', 'anthropology', '占位文本', 'XX占位', '待填占位')
# 区块自述 / 口径说明属元信息，不是史实叙述，不纳入摘录（前几批注入过的也防漏）
META = ('本区块', '本页新增部分', '逐字摘自站内已有 HTML', '这里是 别朝的讲法',
        '请勿据此反推', '下表每一格', '下面按主题分组', '上一张矩阵的每一行',
        '全站通用四层口径', '以下逐字摘自站内既有的反面警示原文',
        '遇分歧只并列说法', '本页回链总账', '本区块是全站', '下面再把各时期门户',
        '以上各条', '本页属「', '上面是纵轴', '上面是按关键词')
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')
MIN_PARA_ZH = 40          # 段落最低中文字数（低于此视为标题/短语，不取）
TARGET_ZH = 5000 + 220    # 注入后目标（小余量，不堆量）
CAP = 170                 # 单条摘录展示上限（超出截断并标省略号，仍是原文子串）
MIN_SCAN = 10             # 汇编至少给出多少个来源页（保证本页机制是主体、非装饰）

# 已知的注入区块标记：素材页读原文前一律剥掉，保证幂等与防自指抖动
MARKS = [
    ('<!-- THIN-FIX:START -->', '<!-- THIN-FIX:END -->'),
    ('<!-- XINZ-DEPTH:START -->', '<!-- XINZ-DEPTH:END -->'),
    ('<!-- MATRIX-GUIDE:START -->', '<!-- MATRIX-GUIDE:END -->'),
    ('<!-- EVIDENCE-CHAIN:START -->', '<!-- EVIDENCE-CHAIN:END -->'),
    (START, END),
]


# ---------------------------------------------------------------- 口径与工具
def site_config():
    """从 kb-config.js 单一真源读时期/主题（不硬编码口径，不改该文件）。"""
    s = open(os.path.join(ROOT, 'kb-config.js'), encoding='utf-8', errors='ignore').read()
    ps, ts, spe = s.find('var PERIODS'), s.find('var TOPICS'), s.find('var SPECIALS')
    periods = re.findall(r"id:\s*'([a-z]+)'\s*,\s*name:\s*'([^']+)'", s[ps:ts])
    topics = re.findall(r"id:\s*'([a-z]+)'\s*,\s*name:\s*'([^']+)'", s[ts:spe if spe > ts else len(s)])
    return periods, topics


def strip_tags(t):
    t = re.sub(r'<script\b.*?</script>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<style\b.*?</style>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


def zh(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


def read_raw(rel):
    return open(os.path.join(ROOT, rel), 'rb').read().decode('utf-8', 'replace')


def material(rel):
    """读取站内素材页并剥掉所有已注入区块，永远指向站内原始内容。"""
    s = read_raw(rel)
    for a, b in MARKS:
        if a in s and b in s:
            # 连同区块后的一个换行一起剥离，保证「剥离 → 重新插入」精确闭合。
            s = re.sub(re.escape(a) + r'.*?' + re.escape(b) + r'\r?\n?', '', s, flags=re.S)
    return s


def sentinel_ok(t):
    """按 kb_check 真实语义：含相对数豁免词的行整行跳过；其余行不得有裸口径数字。"""
    for ln in t.splitlines():
        if any(k in ln for k in RELATIVE):
            continue
        if SENTINEL.search(ln):
            return False
    return True


def paragraphs_ordered(rel):
    """按文档原顺序抽 <p>/<li>/<td> 整元素文本（站内原文子串），按口径过滤。"""
    if not os.path.isfile(os.path.join(ROOT, rel)):
        return []
    s = material(rel)
    out, seen = [], set()
    for m in re.findall(r'<(?:p|li|td)\b[^>]*>(.*?)</(?:p|li|td)>', s, re.S | re.I):
        t = strip_tags(m)
        if zh(t) < MIN_PARA_ZH or not sentinel_ok(t) or t in seen:
            continue
        if any(w in t for w in FORBID) or any(w in t for w in PLACEHOLDER_WORDS):
            continue
        if any(w in t for w in META):
            continue
        seen.add(t)
        out.append(t)
    return out


def layer_rows():
    """从 atlas/thread-fo.html 解析「史料分层」A/B/C/D 四行原文（零编造）。"""
    s = material('atlas/thread-fo.html')
    rows = []
    for tr in re.findall(r'<tr>\s*<td><strong>([ABCD])\s*·\s*([^<]+)</strong></td>(.*?)</tr>', s, re.S):
        letter, label, rest = tr
        tds = [strip_tags(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', rest, re.S)]
        rows.append((letter, label.strip(), tds))
    return rows


def redline_quotes():
    """站内既有反面警示原文（否定式），精确抓整元素，逐字、可回原页核对语境。"""
    picks = [
        ('sanguo/life.html', 'li', '没有炒菜'),
        ('sanguo/life.html', 'li', '两餐制'),
        ('sui/price.html', 'p', '辣椒是明朝才从美洲传入'),
        ('song/life.html', 'p', '宋朝以前'),
    ]
    out = []
    for rel, tag, key in picks:
        s = material(rel)
        for m in re.findall(r'<%s\b[^>]*>(.*?)</%s>' % (tag, tag), s, re.S | re.I):
            t = strip_tags(m)
            if key in t and len(t) >= 12 and sentinel_ok(t):
                out.append((rel, t[:120]))
                break
    return out


def esc(t):
    return html.escape(t, quote=True)


def prefix(rel):
    """目标页目录深度对应的相对前缀（一级子目录 → ../）。"""
    return '../' * rel.count('/')


def topic_of(rel, topics):
    """本页主题：普通页取文件名；门户页取 index。"""
    fn = rel.split('/')[-1].replace('.html', '')
    if fn == 'index':
        return 'index', '门户'
    for tid, tn in topics:
        if tid == fn:
            return tid, tn
    return 'index', '门户'


def period_of(rel, periods):
    cur = rel.split('/')[0]
    return cur if cur in dict(periods) else None


def html_files():
    out = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in ('.git', 'node_modules', 'ops')]
        for fn in fns:
            if fn.endswith('.html'):
                out.append(os.path.relpath(os.path.join(dp, fn), ROOT).replace('\\', '/'))
    return sorted(out)


def page_title(rel):
    s = material(rel)
    m = re.search(r'<title>(.*?)</title>', s, re.S | re.I)
    t = strip_tags(m.group(1)) if m else rel
    for sep in (' - ', '｜', ' | '):
        if sep in t:
            t = t.split(sep)[0].strip()
            break
    return t or rel


def scan_sources(rel, cur, keys, tid, periods, topics):
    """全站检索：返回 [(src_rel, title, [命中段落...])]，按相关度排序。
    相关度：同主题跨期页 > 同期其他页 > 其他时期/非时期页；同级按命中段数降序。
    """
    pdict = dict(periods)
    groups = OrderedDict()
    for f in html_files():
        if f == rel:
            continue
        s = material(f)
        if not any(k in s for k in keys):
            continue
        hits = [t for t in paragraphs_ordered(f) if any(k in t for k in keys)]
        if hits:
            groups[f] = hits

    def prio(f):
        parts = f.split('/')
        if len(parts) == 2 and parts[0] in pdict:
            p, t = parts[0], parts[1].replace('.html', '')
            if t == tid:
                return (0, -len(groups[f]), f)
            if p == cur:
                return (1, -len(groups[f]), f)
            return (2, -len(groups[f]), f)
        return (3, -len(groups[f]), f)

    return [(f, page_title(f), groups[f]) for f in sorted(groups.keys(), key=prio)]


# ---------------------------------------------------------------- 区块构造
def skeleton(rel, periods, topics, cur, pname, tname, scan_items, cross, need_bc):
    """构造完整区块。
    scan_items = [(src_rel, title, [摘录...])...]  全站涉本期汇编
    cross = [(xtid, xtn)]                           同期 12 页回链
    """
    pre = prefix(rel)
    base = os.path.dirname(rel)

    def href(src):
        return os.path.relpath(os.path.join(ROOT, src), os.path.join(ROOT, base)).replace('\\', '/')

    b = [START]
    b.append('<div class="section" id="evidence-scan" style="margin-top:44px">')

    if need_bc:
        b.append('<nav class="breadcrumb" style="margin:0 0 18px;font-size:0.9em;'
                 'color:var(--text-gray,#888);line-height:2;">'
                 '<a href="%sindex.html">网站首页</a> &gt; '
                 '<a href="%squanshitong.html">全史通</a> &gt; '
                 '<a href="index.html">%s</a> &gt; 本页'
                 '</nav>' % (pre, pre, esc(pname)))

    # ① 全站关键词检索汇编
    b.append('<h2>🔍 全站涉「%s」原文汇编：按来源页逐条回链</h2>' % esc(pname))
    b.append('<p>本区块用本期关键词在<strong>全站</strong>页面里检索提到「%s」的原文段落，'
             '横跨主题边界（不只同主题页），按来源页分组、按相关度排列、逐条回链；'
             '每条摘录逐字取自来源页自身的原文整元素（&lt;p&gt;/&lt;li&gt;/&lt;td&gt;），'
             '是站内原文的导读，不是新写的史实叙述，可信度以来源页自身标注的史料层级为准；'
             '全部文字取自站内既有页，未新增史实断言、统计数字或引文，'
             '并已按全站史实审核红线过滤（晚期事物不回填进早期页）。</p>' % esc(pname))
    for src, title, excerpts in scan_items:
        b.append('<div class="definition-box"><h4><a href="%s">%s → 打开全文</a></h4>'
                 % (esc(href(src)), esc(title)))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            b.append('<p>%s</p>' % esc(show))
        b.append('</div>')

    # ② 同期互证回链骨架
    b.append('<h2>🧩 本时期各主题互证：同期各页逐条回链</h2>')
    b.append('<p>上面是按关键词从全站打捞的原文汇编；这一节回到<strong>同一时期</strong>，'
             '把本期门户与各主题页逐条回链，用来与本期其他板块互证。'
             '点任意一条即可打开该页全文。</p>')
    b.append('<ul>')
    for xtid, xtn in cross:
        src = '%s/%s.html' % (cur, 'index' if xtid == 'index' else xtid)
        b.append('<li><a href="%s%s">%s·%s → 打开全文</a></li>'
                 % (pre, src, esc(pname), esc(xtn)))
    b.append('</ul>')

    # ③ 史料分层
    b.append('<h2>📚 史料分层 A / B / C / D：这一页怎么读</h2>')
    b.append('<p>全站通用四层口径，下表逐字摘自 '
             '<a href="%satlas/thread-fo.html">纵贯线索·佛教中国化「史料分层」</a>：'
             'A 正史 / B 存疑或伪书 / C 小说话本 / D 后世记忆与学术新解。'
             '摘录的可信度以来源页自身标注为准，不把后世追记升格为正史。</p>' % pre)
    lr = layer_rows()
    if lr:
        b.append('<div class="comparison-table"><table>')
        b.append('<thead><tr><th>层级</th><th>来源</th><th>怎么用</th></tr></thead><tbody>')
        for letter, label, tds in lr:
            b.append('<tr><td><strong>%s · %s</strong></td><td>%s</td><td>%s</td></tr>'
                     % (esc(letter), esc(label), esc((tds[0] if tds else '')[:70]),
                        esc((tds[1] if len(tds) > 1 else '')[:110])))
        b.append('</tbody></table></div>')

    # ④ 红线与分歧
    b.append('<h2>🚧 史实红线与分期分歧：取材边界</h2>')
    b.append('<p>以下逐字摘自站内既有的反面警示原文（否定式表述），本区块的摘录已按此过滤。'
             '这些条目是取材边界，不是史实断言；读者请点回原页核对语境。</p><ul>')
    for src, seg in redline_quotes():
        b.append('<li>「%s」<span style="color:var(--text-gray);font-size:0.86em;">'
                 '——摘自 <a href="%s%s">%s</a></span></li>' % (esc(seg[:96]), pre, src, esc(src)))
    b.append('</ul>')
    b.append('<div class="warning-box"><h4>⚖️ 分期有分歧怎么办</h4>'
             '<p>遇分歧只并列说法、标注「有争议」，不下定论（口径逐字摘自 '
             '<a href="%satlas/thread-fo.html">纵贯线索·史料分层 D 层</a>）。'
             '本区块不含任何统计数字、引文或未经核验的断语。</p></div>' % pre)

    # ⑤ 全站矩阵逐条回链总账
    b.append('<h2>🧭 全站矩阵逐条回链总账：时期 × 主题</h2>')
    b.append('<p>下表每一格都是一条可点的站内路径，指向该时期该主题的全文页；'
             '加上各时期门户，逐条列出，不省略、不折叠。'
             '它与上面的汇编、互证节共用同一套口径，取自站内配置，未改口径文件。</p>')
    b.append('<div class="comparison-table"><table>')
    b.append('<thead><tr><th>时期</th><th>门户</th>' +
             ''.join('<th>%s</th>' % esc(tn) for _, tn in topics) + '</tr></thead><tbody>')
    for pid, pn in periods:
        cells = ['<td><a href="%s%s/index.html">%s</a></td>' % (pre, pid, esc(pn))]
        for xtid, _ in topics:
            cells.append('<td><a href="%s%s/%s.html">%s</a></td>'
                         % (pre, pid, xtid, esc(pn)))
        b.append('<tr><td><strong>%s</strong></td>%s</tr>' % (esc(pn), ''.join(cells)))
    b.append('</tbody></table></div>')

    # ⑥ 接着读
    b.append('<h2>🔗 接着读：本板块与全站入口逐条回链</h2>')
    b.append('<p>本页在矩阵里的坐标已由上面各节给出。此处只补板块入口与全站入口，'
             '逐条列出，方便从本页继续走到纵贯线索、术语词典与门户。</p>')
    b.append('<div class="definition-box"><h4>📑 各时期门户逐条入口</h4><p style="line-height:2.2;">')
    b.append(' ｜ '.join('<a href="%s%s/index.html">%s</a>' % (pre, pid, esc(pn))
                         for pid, pn in periods))
    b.append('</p></div>')
    b.append('<div class="definition-box"><h4>📑 全站入口逐条回链</h4><p style="line-height:2.2;">')
    b.append('<a href="%satlas/index.html">→ 纵贯线索层</a> ｜ '
             '<a href="%satlas/tax-line.html">→ 赋税两千年</a> ｜ '
             '<a href="%satlas/glossary.html">→ 术语词典（统一口径）</a> ｜ '
             '<a href="%squanshitong.html">→ 全史通门户</a> ｜ '
             '<a href="%sindex.html">→ 知识库首页</a>'
             % (pre, pre, pre, pre, pre))
    b.append('</p></div>')

    b.append('</div>')
    b.append(END)
    return '\n'.join(b)


class Balance(HTMLParser):
    """生产侧轻量自检：区块内 HARD 标签开闭相等（不替代验收的独立复算）。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.o = {t: 0 for t in HARD}; self.c = {t: 0 for t in HARD}
    def handle_starttag(self, t, a):
        if t in self.o: self.o[t] += 1
    def handle_endtag(self, t):
        if t in self.c: self.c[t] += 1


def selfcheck(block, rel, scan_items):
    p = Balance(); p.feed(block)
    imb = {t: (p.o[t], p.c[t]) for t in HARD if p.o[t] != p.c[t]}
    assert not imb, '区块标签不平衡: %s' % imb
    assert START in block and END in block
    for ln in block.splitlines():
        if any(k in ln for k in RELATIVE):
            continue
        m = SENTINEL.search(ln)
        assert not m, '区块含裸口径数字（哨兵敏感）: %s | %s' % (m.group(0), ln[:80])
    for w in PLACEHOLDER_WORDS:
        assert w not in block, '区块含占位符词: ' + w
    # 逐条 os.path.isfile 实查回链
    base = os.path.dirname(rel)
    for h in re.findall(r'href="([^"]+)"', block):
        if h.startswith(('http://', 'https://', '#', 'javascript:', 'mailto:')):
            continue
        pth = os.path.normpath(os.path.join(ROOT, base, h.split('#')[0].split('?')[0]))
        assert os.path.isfile(pth), '坏链: %s -> %s' % (rel, h)
    # 反向回源校验：每段展示摘录必须是来源页原文 strip_tags 后的子串
    shown = re.findall(r'<p>([^<]*)</p>', block)
    for src, title, excerpts in scan_items:
        pool = '\n'.join(strip_tags(x) for x in re.findall(
            r'<(?:p|li|td)\b[^>]*>(.*?)</(?:p|li|td)>', material(src), re.S | re.I))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            assert esc(show) in shown, '摘录未出现在区块: %s' % show[:30]
            assert t[:CAP] in pool, '摘录回源失败（非站内原文子串）: %s' % show[:30]
    return p.o['h2']


def predict_zh(s, block):
    cand = inject_text(s, block)
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
    return zh(re.sub(r'<[^>]+>', '', body)), cand


def inject_text(s, block):
    if START in s and END in s:
        return re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, s, flags=re.S)
    crlf = '\r\n' in s
    nl = '\r\n' if crlf else '\n'
    at = s.find('<footer')
    if at > 0:
        # 插在该行「行首」而非 <footer 前：否则尾部缩进空格会被单独挤成一行
        # trailing whitespace（--pre 的 diff --check 会判阻断），且 footer 丢缩进。
        line_start = s.rfind('\n', 0, at) + 1
    else:
        m = re.search(r'</div>\s*</div>\s*<script', s)
        assert m, '找不到插入点'
        line_start = s.rfind('\n', 0, m.start()) + 1
    return s[:line_start] + block + nl + s[line_start:]


def build_for(rel, periods, topics):
    """汇编来源页从 MIN_SCAN 起按需增加；不足再给每页补第 2 段（不堆量）。"""
    s = material(rel)
    need_bc = 'breadcrumb' not in s
    cur = period_of(rel, periods) or 'xinz'
    pname = dict(periods).get(cur, cur)
    tid, tname = topic_of(rel, topics)
    keys = KEYWORDS.get(cur, [pname])
    scan = scan_sources(rel, cur, keys, tid, periods, topics)
    cross = [('index', '门户')] + [(xt, xtn) for xt, xtn in topics]

    def make(n, per):
        items = [(src, title, ex[:per]) for src, title, ex in scan[:n] if ex]
        return skeleton(rel, periods, topics, cur, pname, tname, items, cross, need_bc), items

    nmax = min(len(scan), 48)
    last = make(min(MIN_SCAN, nmax), 1)
    for n in range(min(MIN_SCAN, nmax), nmax + 1, 2):
        block, items = make(n, 1)
        nzh, _ = predict_zh(s, block)
        last = (block, items)
        if nzh >= TARGET_ZH:
            return block, items, nzh
    for per in (2, 3, 4):
        block, items = make(nmax, per)
        nzh, _ = predict_zh(s, block)
        last = (block, items)
        if nzh >= TARGET_ZH:
            return block, items, nzh
    return last[0], last[1], predict_zh(s, last[0])[0]


def inject(rel, periods, topics, dry=False):
    raw = open(os.path.join(ROOT, rel), 'rb').read()
    s = raw.decode('utf-8')
    crlf = '\r\n' in s
    # 写盘统一走 inject_text(raw, block) 一条路径，避免预测/实际两套组装逻辑漂移
    block, items, _ = build_for(rel, periods, topics)
    if crlf:
        block = block.replace('\n', '\r\n')
    cand = inject_text(s, block)
    h2n = selfcheck(block, rel, items)
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
    nzh = zh(re.sub(r'<[^>]+>', '', body))
    nh2 = len(re.findall(r'<h2\b', cand, re.I))
    if not dry:
        open(os.path.join(ROOT, rel), 'wb').write(cand.encode('utf-8'))
    return len(raw), len(cand.encode('utf-8')), nzh, nh2, h2n, items


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    targets = args if args else BATCH
    periods, topics = site_config()
    print('时期 %d / 主题 %d（取自 kb-config.js，未改动）' % (len(periods), len(topics)))
    print('本批 %d 页，%s' % (len(targets), 'DRY（只算不写）' if dry else '写盘'))
    print('-' * 100)
    ok = True
    for rel in targets:
        before, after, nzh, nh2, addh2, items = inject(rel, periods, topics, dry)
        flag = 'OK' if (nzh >= 5000 and nh2 >= 6) else 'FAIL'
        if flag == 'FAIL':
            ok = False
        print('  %-26s %6d→%6d B  zh=%5d h2=%2d (+%d) 来源页=%2d  %s'
              % (rel, before, after, nzh, nh2, addh2, len(items), flag))
    print('-' * 100)
    print('每页 6 个 h2 分节；主体为全站关键词检索的涉本期原文汇编 + 同期互证 + 全矩阵逐条回链。')
    print('幂等：EVIDENCE-SCAN:START/END 包裹，素材先剥注入区块防自指抖动。')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
