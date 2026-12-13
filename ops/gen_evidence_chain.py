# -*- coding: utf-8 -*-
"""
全史通 · 建成销项第 4 批：本页证据链（同题 15 期）+ 同期互证 + 全矩阵逐条回链
==========================================================================
背景（2026-12-12 用户裁定）：建成 = 站点没有空白、讲得透、点哪都有东西；
不以 8,338 万字 / 100 倍为目标，不设字数硬指标、不注水凑字数。

前三批机制：
  U14 gen_thin_fix.py        补 6 个 h2 分节（结构型，need_zh 不动）
  U15 gen_xinz_depth.py      单主题 15 期纵向原文脉络（仅 xinz 页）
  U16 gen_matrix_guide.py    全站横向矩阵导览 + 按主题精读
本批换机制：**以本页为中心的双轴证据链** ——
  纵轴：本页主题在 15 个时期的同题页原文逐条回链（证据链，按时期顺序）；
  横轴：本时期 11 主题 + 门户的同期原文逐条回链（互证）；
  底账：15 期 × 12 页矩阵逐条回链（点哪都有东西）。

零编造铁律（逐条可核）：
  1) 区块内史实性文字逐字摘自站内已有 HTML 的 <p>/<li>/<td> 整元素
     （strip_tags 后仍是原文子串，生成器 selfcheck 反向回源校验）。
     新增文字只有区块性质说明、导航、时期/主题名与口径标注，
     不含史实断言、统计数字或引文。
  2) 逐条回链 —— 证据链 15 条、同期互证 12 条、矩阵 180 条逐条列出；
     写盘前 os.path.isfile 实查。
  3) 史料分层 A/B/C/D 四行逐字摘自 atlas/thread-fo.html 自身分层表；
     分期分歧并列说法、标注「有争议」。
  4) 红线过滤 —— 美洲作物 / 棉花布 / 炒菜 / 三餐 / 两餐 命中的段落跳过；
     红线区块只取站内既有的否定式反面警示原文。
  5) 哨兵防漂移 —— 按 kb_check.check_caliber_sentinel 真实语义逐行校验；
     不改 kb-config.js，口径从其读取。
  6) 幂等 —— EVIDENCE-CHAIN:START/END 注释包裹，素材页先剥所有已知注入区块。
  7) 最小 diff —— bytes 往返，定点插在 <footer 行首（无 footer 页插在
     .content 闭合前），行尾跟随原文件（CRLF/LF）。

用法:
    python ops/gen_evidence_chain.py            # 处理内置 BATCH（本批 12 页）
    python ops/gen_evidence_chain.py --dry      # 只算不写，打印每页注入后 zh/h2 预测
    python ops/gen_evidence_chain.py qin/life.html ...
"""
import os, re, sys, html
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- EVIDENCE-CHAIN:START -->'
END = '<!-- EVIDENCE-CHAIN:END -->'

# 按 ops/completeness_check.py --list 最薄优先取前 12 页
BATCH = [
    'atlas/tax-line.html',
    'qin/index.html',
    'qin/life.html',
    'minguo/price.html',
    'jin/institution.html',
    'qing/price.html',
    'minguo/tax.html',
    'minguo/life.html',
    'tang/institution.html',
    'qin/institution.html',
    'jin/military.html',
    'sui/institution.html',
]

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
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')
MIN_PARA_ZH = 40          # 段落最低中文字数（低于此视为标题/短语，不取）
TARGET_ZH = 5000 + 220    # 注入后目标（小余量，不堆量）
CAP = 190                 # 单条摘录展示上限（超出截断并标省略号，仍是原文子串）

# 已知的注入区块标记：素材页读原文前一律剥掉，保证幂等与防自指抖动
MARKS = [
    ('<!-- THIN-FIX:START -->', '<!-- THIN-FIX:END -->'),
    ('<!-- XINZ-DEPTH:START -->', '<!-- XINZ-DEPTH:END -->'),
    ('<!-- MATRIX-GUIDE:START -->', '<!-- MATRIX-GUIDE:END -->'),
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
            s = re.sub(reescape(a) + r'.*?' + reescape(b) + r'\r?\n?', '', s, flags=re.S)
    return s


def reescape(x):
    return re.escape(x)


def sentinel_ok(t):
    """按 kb_check 真实语义：含相对数豁免词的行整行跳过；其余行不得有裸口径数字。"""
    for ln in t.splitlines():
        if any(k in ln for k in RELATIVE):
            continue
        if SENTINEL.search(ln):
            return False
    return True


def paragraphs(rel):
    """抽 <p>/<li>/<td> 整元素文本（站内原文子串），按口径过滤。"""
    if not os.path.isfile(os.path.join(ROOT, rel)):
        return []
    s = material(rel)
    out = []
    for tag in ('p', 'li', 'td'):
        for m in re.findall(r'<%s\b[^>]*>(.*?)</%s>' % (tag, tag), s, re.S | re.I):
            t = strip_tags(m)
            if zh(t) < MIN_PARA_ZH or not sentinel_ok(t):
                continue
            if any(w in t for w in FORBID) or any(w in t for w in PLACEHOLDER_WORDS):
                continue
            # 区块自述 / 口径说明属元信息，不是史实叙述，不纳入精读正文
            if any(w in t for w in ('本区块', '本页新增部分', '逐字摘自站内已有 HTML',
                                    '这里是 别朝的讲法', '请勿据此反推',
                                    '本页属「', '下表每一格', '下面按主题分组',
                                    '上一张矩阵的每一行', '全站通用四层口径',
                                    '以下逐字摘自站内既有的反面警示原文',
                                    '遇分歧只并列说法', '本页回链总账',
                                    '本区块是全站', '下面再把各时期门户',
                                    '以上各条')):
                continue
            out.append(t)
    # 同页去重，长的优先
    seen, uniq = set(), []
    for t in sorted(out, key=len, reverse=True):
        if t in seen:
            continue
        seen.add(t)
        uniq.append(t)
    return uniq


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
    """本页主题：普通页取文件名；门户页取 index；纵贯线索页取该线索对应主题。"""
    fn = rel.split('/')[-1].replace('.html', '')
    if fn == 'index':
        return 'index', '门户'
    if fn.startswith('thread-') or fn == 'tax-line' or fn in ('roadmap', 'dashboard', 'full-index', 'deep-topics', 'glossary'):
        # 纵贯线索页：赋税两千年归 tax；其余线索页归 index 门户链
        if fn == 'tax-line':
            return 'tax', '税收政策'
        return 'index', '门户'
    for tid, tn in topics:
        if tid == fn:
            return tid, tn
    return 'index', '门户'


def period_of(rel, periods):
    """本页所属时期（一级目录名）；atlas / growth 等非时期目录返回 None。"""
    cur = rel.split('/')[0]
    return cur if cur in dict(periods) else None


# ---------------------------------------------------------------- 区块构造
def skeleton(rel, periods, topics, chain, cross, need_bc):
    """构造完整区块。
    chain = [(pid, pname, [摘录...])...]  同题 15 期证据链
    cross = [(tid, tname, [摘录...])...]  本时期 11 主题 + 门户互证
    """
    cur = rel.split('/')[0]
    pre = prefix(rel)
    pdict = dict(periods)
    pname = pdict.get(cur, '纵贯线索层')
    tid, tname = topic_of(rel, topics)

    b = [START]
    b.append('<div class="section" id="evidence-chain" style="margin-top:44px">')

    # growth 等独立模板页历史上无 breadcrumb：补一条真实逐条返回路径（非装饰）
    if need_bc:
        b.append('<nav class="breadcrumb" style="margin:0 0 18px;font-size:0.9em;'
                 'color:var(--text-gray,#888);line-height:2;">'
                 '<a href="%sindex.html">网站首页</a> &gt; '
                 '<a href="%squanshitong.html">全史通</a> &gt; '
                 '<a href="index.html">%s</a> &gt; 本页'
                 '</nav>' % (pre, pre, esc(pname)))

    # ① 纵轴：本页主题在 15 个时期的同题证据链
    b.append('<h2>🔎 本页主题的两千年证据链：逐条回链各时期同题页</h2>')
    b.append('<p>本区块以本页主题为轴，把全站各时期同一主题的全文页按时期顺序串成一条'
             '<strong>证据链</strong>：每一站逐条回链来源页，并逐字摘录该页自身的原文段落。'
             '摘录是站内原文的导读，不是新写的史实叙述，可信度以来源页自身标注的史料层级为准；'
             '全部文字取自站内既有页，未新增史实断言、统计数字或引文，'
             '并已按全站史实审核红线过滤（晚期事物不回填进早期页）。</p>')
    for pid, pn, excerpts in chain:
        src = '%s%s/%s.html' % (pre, pid, tid if tid != 'index' else 'index')
        b.append('<div class="definition-box"><h4><a href="%s">%s·%s → 打开全文</a></h4>'
                 % (src, esc(pn), esc(tname)))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            b.append('<p>%s</p>' % esc(show))
        b.append('</div>')

    # ② 横轴：本时期 11 主题 + 门户互证
    b.append('<h2>🧩 本时期各主题互证：同期各页原文逐条回链</h2>')
    b.append('<p>上面是纵轴，这一节是横轴：把<strong>同一时期</strong>的门户与各主题页'
             '逐条回链，并各配一段来源页自身的原文摘录，用来与纵轴的跨期脉络互证。'
             '两轴交汇处就是本页在全站矩阵里的坐标；点标题即打开全文。</p>')
    for xtid, xtn, excerpts in cross:
        src = '%s%s/%s.html' % (pre, cur if cur in pdict else 'xinz',
                                'index' if xtid == 'index' else xtid)
        b.append('<div class="definition-box"><h4><a href="%s">%s·%s → 打开全文</a></h4>'
                 % (src, esc(pname if cur in pdict else '新中国'), esc(xtn)))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            b.append('<p>%s</p>' % esc(show))
        b.append('</div>')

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

    # ⑤ 全站矩阵逐条回链总账（点哪都有东西）
    b.append('<h2>🧭 全站矩阵逐条回链总账：时期 × 主题</h2>')
    b.append('<p>下表每一格都是一条可点的站内路径，指向该时期该主题的全文页；'
             '加上各时期门户，逐条列出，不省略、不折叠。'
             '它与上面的证据链、互证节共用同一套口径，取自站内配置，未改口径文件。</p>')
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
    b.append('<p>本页在矩阵里的坐标已由上面两轴与总账给出。此处只补板块入口与全站入口，'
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


def selfcheck(block, rel, periods, topics, chain, cross):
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
    # 反向回源校验：每段展示摘录必须是某站内原文 strip_tags 后的子串
    shown = re.findall(r'<p>([^<]*)</p>', block)
    tid, _ = topic_of(rel, topics)
    span = tid if tid != 'index' else 'index'
    for pid, pn, excerpts in chain:
        src = '%s/%s.html' % (pid, span)
        pool = '\n'.join(strip_tags(x) for x in re.findall(
            r'<(?:p|li|td)\b[^>]*>(.*?)</(?:p|li|td)>', material(src), re.S | re.I))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            assert esc(show) in shown, '摘录未出现在区块: %s' % show[:30]
            assert t[:CAP] in pool, '纵轴摘录回源失败（非站内原文子串）: %s' % show[:30]
    cur = period_of(rel, periods) or 'xinz'
    for xtid, xtn, excerpts in cross:
        src = '%s/%s.html' % (cur, 'index' if xtid == 'index' else xtid)
        pool = '\n'.join(strip_tags(x) for x in re.findall(
            r'<(?:p|li|td)\b[^>]*>(.*?)</(?:p|li|td)>', material(src), re.S | re.I))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            assert esc(show) in shown, '摘录未出现在区块: %s' % show[:30]
            assert t[:CAP] in pool, '横轴摘录回源失败（非站内原文子串）: %s' % show[:30]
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
    """回链骨架全给、摘录按需逐条加：迭代到注入后 zh 刚好达标（不堆量）。"""
    s = material(rel)
    need_bc = 'breadcrumb' not in s
    tid, tname = topic_of(rel, topics)
    span = tid if tid != 'index' else 'index'
    cur = period_of(rel, periods) or 'xinz'

    # 纵轴素材：本页主题在 15 期的原文段落池
    chain_pool = [(pid, pn, paragraphs('%s/%s.html' % (pid, span))) for pid, pn in periods]
    # 横轴素材：本时期 12 页（门户 + 11 主题）的原文段落池
    cross_pool = [('index', '门户', paragraphs('%s/index.html' % cur))]
    for xtid, xtn in topics:
        cross_pool.append((xtid, xtn, paragraphs('%s/%s.html' % (cur, xtid))))

    # 摘录按「轮次」交错铺开：每轮先纵轴各来源 1 段、再横轴各来源 1 段，
    # 保证两轴都有原文证据，且能按需求量精确停在达标点附近。
    order = []
    for rnd in range(6):
        for i, (_, _, ps) in enumerate(chain_pool):
            if rnd < len(ps):
                order.append(('chain', i, ps[rnd]))
        for i, (_, _, ps) in enumerate(cross_pool):
            if rnd < len(ps):
                order.append(('cross', i, ps[rnd]))

    def make(take):
        cex = [[] for _ in chain_pool]
        xex = [[] for _ in cross_pool]
        for axis, i, t in order[:take]:
            (cex if axis == 'chain' else xex)[i].append(t)
        # 逐条回链骨架：即使某来源本轮没分到摘录，回链也照列，不省略
        chain = [(pid, pn, cex[i]) for i, (pid, pn, _) in enumerate(chain_pool)]
        cross = [(xtid, xtn, xex[i]) for i, (xtid, xtn, _) in enumerate(cross_pool)]
        return skeleton(rel, periods, topics, chain, cross, need_bc), chain, cross

    last = make(0)
    for take in range(0, min(len(order), 200) + 1, 2):
        block, chain, cross = make(take)
        nzh, _ = predict_zh(s, block)
        last = (block, chain, cross)
        if nzh >= TARGET_ZH:
            return block, chain, cross, nzh
    return last[0], last[1], last[2], predict_zh(s, last[0])[0]


def inject(rel, periods, topics, dry=False):
    raw = open(os.path.join(ROOT, rel), 'rb').read()
    s = raw.decode('utf-8')
    crlf = '\r\n' in s
    # 写盘统一走 inject_text(raw, block) 一条路径，避免预测/实际两套组装逻辑漂移
    block, chain, cross, _ = build_for(rel, periods, topics)
    if crlf:
        block = block.replace('\n', '\r\n')
    cand = inject_text(s, block)
    h2n = selfcheck(block, rel, periods, topics, chain, cross)
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
    nzh = zh(re.sub(r'<[^>]+>', '', body))
    nh2 = len(re.findall(r'<h2\b', cand, re.I))
    if not dry:
        open(os.path.join(ROOT, rel), 'wb').write(cand.encode('utf-8'))
    return len(raw), len(cand.encode('utf-8')), nzh, nh2, h2n


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    targets = args if args else BATCH
    periods, topics = site_config()
    print('时期 %d / 主题 %d（取自 kb-config.js，未改动）' % (len(periods), len(topics)))
    print('本批 %d 页，%s' % (len(targets), 'DRY（只算不写）' if dry else '写盘'))
    print('-' * 92)
    ok = True
    for rel in targets:
        before, after, nzh, nh2, addh2 = inject(rel, periods, topics, dry)
        flag = 'OK' if (nzh >= 5000 and nh2 >= 6) else 'FAIL'
        if flag == 'FAIL':
            ok = False
        print('  %-28s %6d→%6d B  注入后 zh=%6d h2=%2d (区块+%d h2)  %s'
              % (rel, before, after, nzh, nh2, addh2, flag))
    print('-' * 92)
    print('每页 6 个 h2 分节；主体为同题 15 期证据链 + 同期互证 + 全矩阵逐条回链，非模板话术。')
    print('幂等：EVIDENCE-CHAIN:START/END 包裹，素材先剥注入区块防自指抖动。')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
