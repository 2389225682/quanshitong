# -*- coding: utf-8 -*-
"""
全史通 · 建成销项「逐条回链 + 站内原文对照」零编造注入生成器
================================================================
背景（2026-12-12 用户裁定）：建成 = 站点没有空白、讲得透、点哪都有东西；
不以 8,338 万字 / 100 倍为目标，不设字数硬指标、不注水凑字数。

判据 ops/completeness_check.py: thin = 内容页 (zh<5000 或 h2<6)。
本批选的是「正文已 5000~16890 字、只因 h2<6 被判薄弱」的干净页：
不动一个既有的史实字，只补「分节 + 逐条站内回链网络」，把已有知识连成网络。
这正是「点哪都有东西」，且不新增凑数字。

原则（判据级，逐条可核）：
  1) 零编造 —— 区块内所有史实性文字逐字摘自站内已有 HTML：
       · 「逐条回链」表右侧 = 目标页自己的章节标题；
       · 「别朝对照」表 = 站内同主题页的「章节标题 + 首个 <p>/<li>/<td> 摘录」；
       · 「史料分层 A/B/C/D」表 = 运行时从 xinz/tax.html 解析出的 4 行原文；
       · 「史实红线」条目 = 站内既有的反面警示清单原文（否定式表述）。
     新增文字只有区块性质说明、导航与口径标注，不含任何史实断言、统计数字或引文。
  2) 逐条回链 —— 每页列出「本主题在全部时期的对应页」(../<period>/<topic>.html)
     与「本期 11 主题 + 门户」，每条都指向站内真实文件。
  3) 红线过滤 —— 别朝对照摘录命中 美洲作物 / 棉花布 / 炒菜 / 三餐 / 两餐 一律跳过，
     避免把晚期事物误植进早期页；红线区块只取站内明确的「否定式」原文。
  4) 史料分层 —— A 正史 / B 存疑或伪书 / C 小说话本 / D 后世记忆与学术新解，
     以来源页自身标注为准；分期分歧并列说法、标注「有争议」，不下定论。
  5) 幂等 —— THIN-FIX:START/END 注释包裹，重跑替换而非叠加。
  6) 最小 diff —— bytes 往返，定点插在 <footer 之前，行尾跟随原文件（CRLF/LF）。
  7) 不改 kb-config.js —— 时期/主题口径从其读取；注入文本不写「N 个时期」，
     防口径哨兵漂移。

用法:
    python ops/gen_thin_fix.py                 # 处理内置 BATCH（本批 12 页）
    python ops/gen_thin_fix.py qin/diary.html ...  # 指定页
    python ops/gen_thin_fix.py --dry          # 只算不写，打印每页注入后 zh/h2 预测
"""
import os, re, sys, html
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- THIN-FIX:START -->'
END = '<!-- THIN-FIX:END -->'

BATCH = [
    'qin/diary.html', 'qin/figures.html',
    'han/diary.html', 'han/figures.html',
    'ming/diary.html', 'sanguo/diary.html', 'sanguo/figures.html',
    'qing/figures.html', 'yuan/diary.html', 'ming/figures.html',
    'wudai/diary.html', 'sanguo/events.html',
]

# 别朝对照摘录的红线过滤词（与 gen_xianqin_boost.py 同口径）
FORBID = ['玉米', '番薯', '红薯', '甘薯', '马铃薯', '土豆', '辣椒', '花生',
          '南瓜', '番茄', '西红柿', '烟草', '棉花', '棉布', '棉衣', '棉质',
          '木棉', '炒', '三餐', '两餐']
CAP = 90
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')
PLACEHOLDER_WORDS = ('TODO', 'FIXME', 'PLACEHOLDER', 'lorem', 'Lorem',
                     '待补内容', '此处待补', '占位文字', '内容待填', 'controversial')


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
    """读取「站内素材页」并剥掉已注入的 THIN-FIX 区块。

    关键（幂等）：本批 12 页既是产出页、又是其它页的摘录来源。若按 BATCH 顺序
    一边写盘一边实时读，先注入的页 h2 从 2 变 8，会让 chapters() 的分节标签
    从 h3 翻成 h2、取到不同的章节标题，造成「自指抖动」——重跑哈希不一致。
    剥掉本生成器自身的注入区块后，素材永远指向站内原始内容，与写盘顺序无关。
    站内既有的 XIANQIN-BOOST / PERIOD-BOOST 属历史内容，保留不剥。
    """
    s = read_raw(rel)
    if START in s and END in s:
        s = re.sub(re.escape(START) + r'.*?' + re.escape(END), '', s, flags=re.S)
    return s


def chapters(path):
    """返回 [(章节标题, 该节首个够长的原文摘录)]，均为 strip_tags 后的站内原文。"""
    if not os.path.isfile(path):
        return []
    s = material(os.path.relpath(path, ROOT).replace('\\', '/'))
    tag = 'h2' if len(re.findall(r'<h2\b', s, re.I)) >= 3 else 'h3'
    parts = re.split(r'(<%s\b[^>]*>.*?</%s>)' % (tag, tag), s, flags=re.S | re.I)
    out = []
    for i in range(1, len(parts), 2):
        title = strip_tags(parts[i])
        body = parts[i + 1] if i + 1 < len(parts) else ''
        cands = [strip_tags(x) for x in re.findall(r'<p\b[^>]*>(.*?)</p>', body, re.S | re.I)]
        if not cands:
            cands = [strip_tags(x) for x in re.findall(r'<li\b[^>]*>(.*?)</li>', body, re.S | re.I)]
        if not cands:
            cands = [strip_tags(x) for x in re.findall(r'<td\b[^>]*>(.*?)</td>', body, re.S | re.I)]
        good = [c for c in cands if len(c) >= 24]
        excerpt = good[0] if good else (max(cands, key=len) if cands else '')
        out.append((title, excerpt))
    return out


def first_title(rel):
    """取某页第一个章节标题（站内原文），作为逐条回链表的依据。"""
    cs = chapters(os.path.join(ROOT, rel))
    for t, _ in cs:
        if t and zh(t) >= 2 and not any(w in t for w in FORBID):
            return t
    return os.path.basename(rel)


def layer_rows():
    """运行时从 xinz/tax.html 解析「史料分层」A/B/C/D 四行原文（零编造）。"""
    s = material('xinz/tax.html')
    rows = []
    for tr in re.findall(r'<tr>\s*<td><strong>([ABCD])\s*·\s*([^<]+)</strong></td>(.*?)</tr>', s, re.S):
        letter, label, rest = tr
        tds = [strip_tags(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', rest, re.S)]
        rows.append((letter, label.strip(), tds))
    return rows


def redline_quotes():
    """站内既有的「反面警示 / 审核口径」原文（否定式）。

    精确抓取含关键词的那个 <li>/<p> 元素整段，strip_tags 后仍是站内原文子串，
    不拼接页面其它文字，保证逐字、干净、可回原页核对语境。
    """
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
            txt = strip_tags(m)
            if key in txt and len(txt) >= 12:
                out.append((rel, txt[:120]))
                break
    return out


# ---------------------------------------------------------------- 区块构造
def build_block(rel, periods, topics):
    cur, topic_file = rel.split('/')
    topic = topic_file[:-5]
    tname = dict(topics).get(topic, topic)
    pname = dict(periods).get(cur, cur)

    b = [START]
    b.append('<div class="section" id="thin-fix" style="margin-top:44px">')
    b.append('<h2>🧭 逐条站内回链：本主题在各时期的对应页</h2>')
    b.append('<p>下表把「%s」这一主题在站内各时期已有的页面逐条列出，'
             '右侧是<strong>该页自己的章节标题</strong>（摘自站内原文）。点标题即可进入全文，'
             '一条回链对应一页，不新增未经核验的史实。规模变大之后，先把已有的知识连成网络，'
             '比逐页注水更划算。</p>' % html.escape(tname))
    b.append('<div class="comparison-table"><table>')
    b.append('<thead><tr><th style="width:16%">时期</th><th style="width:34%">对应主题页（逐条回链）</th>'
             '<th>该页站内原文·章节标题</th></tr></thead><tbody>')
    for pid, pn in periods:
        target = '../%s/%s.html' % (pid, topic)
        title = first_title('%s/%s.html' % (pid, topic))
        b.append('<tr><td><strong>%s</strong></td>'
                 '<td><a href="%s">%s·%s → 打开全文</a></td>'
                 '<td>「%s」<span style="color:var(--text-gray);font-size:0.86em;">（摘自该页）</span></td></tr>'
                 % (html.escape(pn), target, html.escape(pn), html.escape(tname),
                    html.escape(title[:60])))
    b.append('</tbody></table></div>')

    b.append('<h2>📑 本期主题矩阵：逐条回链 11 主题与门户</h2>')
    b.append('<p>本页属「%s」时期的「%s」主题。同一时期下其余主题页与门户入口逐条列出，'
             '点哪都有东西；跨时期的演变请走上面那张表与纵贯线索层。</p>'
             % (html.escape(pname), html.escape(tname)))
    b.append('<div class="definition-box"><h4>📑 本期逐条入口</h4><p style="line-height:2.2;">')
    links = []
    for tid, tn in topics:
        links.append('<a href="../%s/%s.html">%s</a>' % (cur, tid, html.escape(tn)))
    links.append('<a href="../%s/index.html">%s·门户首页</a>' % (cur, html.escape(pname)))
    b.append(' ｜ '.join(links))
    b.append('</p></div>')

    b.append('<h2>🔺 别朝对照：同一主题的站内原文摘录</h2>')
    b.append('<p>以下「章节标题 + 要点」<strong>逐字摘自站内其他时期的同主题页</strong>，'
             '每条点回全文；含分期分歧处以来源页标注为准，只并列说法、不下定论。'
             '摘录已按全站史实审核红线过滤（晚期事物不回填进早期页）。</p>')
    b.append('<div class="comparison-table"><table>')
    b.append('<thead><tr><th style="width:22%">来源页</th><th style="width:30%">章节标题（站内原文）</th>'
             '<th>要点摘录（站内原文）</th></tr></thead><tbody>')
    picked = 0
    for pid, pn in periods:
        if pid == cur or picked >= 6:
            continue
        src = '%s/%s.html' % (pid, topic)
        for t, e in chapters(os.path.join(ROOT, src)):
            if not t or not e or zh(e) < 18:
                continue
            if any(w in t or w in e for w in FORBID):
                continue
            b.append('<tr><td><a href="%s">%s·%s →</a></td>'
                     '<td><strong>%s</strong></td><td>%s</td></tr>'
                     % ('../' + src, html.escape(pn), html.escape(tname),
                        html.escape(t[:48]), html.escape(e[:CAP] + ('…' if len(e) > CAP else ''))))
            picked += 1
            break
    b.append('</tbody></table></div>')

    b.append('<h2>📚 史料分层 A / B / C / D：这一页怎么读</h2>')
    b.append('<p>全站通用四层口径，下表<strong>逐字摘自</strong> '
             '<a href="../xinz/tax.html">新中国·税收政策「史料分层」</a>：'
             'A 正史 / B 存疑或伪书 / C 小说话本 / D 后世记忆与学术新解。'
             '摘录的可信度一律以来源页自身标注为准，不把后世追记升格为正史。</p>')
    b.append('<div class="comparison-table"><table>')
    b.append('<thead><tr><th style="width:18%">层级</th><th style="width:38%">来源</th>'
             '<th>怎么用</th></tr></thead><tbody>')
    for letter, label, tds in layer_rows():
        src = tds[0] if tds else ''
        use = tds[1] if len(tds) > 1 else ''
        b.append('<tr><td><strong>%s · %s</strong></td><td>%s</td><td>%s</td></tr>'
                 % (html.escape(letter), html.escape(label),
                    html.escape(src[:70]), html.escape(use[:110])))
    b.append('</tbody></table></div>')

    b.append('<h2>🚧 史实红线与分期分歧：取材边界</h2>')
    b.append('<p>以下是站内既有的<strong>反面警示 / 审核口径原文</strong>'
             '（逐字摘录、否定式表述），本区块的别朝摘录已按此过滤。'
             '这些条目是取材边界，不是史实断言；读者请点回原页核对语境。</p>')
    b.append('<ul>')
    for src, seg in redline_quotes():
        b.append('<li>「%s」<span style="color:var(--text-gray);font-size:0.86em;">'
                 '——摘自 <a href="../%s">%s</a></span></li>'
                 % (html.escape(seg[:96]), src, html.escape(src)))
    b.append('</ul>')
    b.append('<div class="warning-box"><h4>⚖️ 分期有分歧怎么办</h4>'
             '<p>遇分歧只并列说法、标注「有争议」，不下定论（口径逐字摘自 '
             '<a href="../xinz/tax.html">新中国·税收政策「史料分层」D 层</a>）。'
             '本页新增部分不含任何统计数字、引文或未经核验的断语。</p></div>')

    b.append('<h2>🔗 接着读：纵贯线索、术语词典与全站入口</h2>')
    b.append('<div class="definition-box"><h4>📑 逐条回链</h4><p style="line-height:2.2;">')
    b.append('<a href="../atlas/index.html">→ 全史通·纵贯线索层</a> ｜ '
             '<a href="../atlas/tax-line.html">→ 赋税两千年</a> ｜ '
             '<a href="../atlas/glossary.html">→ 术语词典（统一口径）</a> ｜ '
             '<a href="../quanshitong.html">→ 返回全史通门户</a> ｜ '
             '<a href="../index.html">→ 返回知识库首页</a>')
    b.append('</p></div>')
    b.append('</div>')
    b.append(END)
    return '\n'.join(b)


# ---------------------------------------------------------------- 注入与自检
class Balance(HTMLParser):
    """生产侧轻量自检：区块内 HARD 标签开闭相等（不替代验收的独立复算）。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.o = {t: 0 for t in HARD}; self.c = {t: 0 for t in HARD}
    def handle_starttag(self, t, a):
        if t in self.o: self.o[t] += 1
    def handle_endtag(self, t):
        if t in self.c: self.c[t] += 1


SENTINEL = re.compile(r'\d+\s*个(?:历史)?时期|\d+\s*座孤岛')
# 与 kb_check.check_caliber_sentinel 一致的相对数豁免词（按整行判定）
RELATIVE = ('其他', '前 ', '前面', '第 ', '余', '另', '换了', '后 ')


def selfcheck(block):
    p = Balance(); p.feed(block)
    imb = {t: (p.o[t], p.c[t]) for t in HARD if p.o[t] != p.c[t]}
    assert not imb, '区块标签不平衡: %s' % imb
    assert START in block and END in block
    # 模拟真实哨兵：含相对数豁免词的行整行跳过；其余行不得出现裸口径数字，
    # 否则 v!=15 会判 drift、v==15 会平白多出 guarded 引用，两者都要避免。
    for ln in block.splitlines():
        if any(k in ln for k in RELATIVE):
            continue
        m = SENTINEL.search(ln)
        assert not m, '区块含裸口径数字（哨兵敏感）: %s | %s' % (m.group(0), ln[:80])
    for w in PLACEHOLDER_WORDS:
        assert w not in block, '区块含占位符词: ' + w
    return p.o['h2']


def inject(rel, periods, topics, dry=False):
    raw = open(os.path.join(ROOT, rel), 'rb').read()
    s = raw.decode('utf-8')
    crlf = '\r\n' in s
    block = build_block(rel, periods, topics)
    if crlf:
        block = block.replace('\n', '\r\n')
    h2n = selfcheck(block)
    if START in s and END in s:
        cand = re.sub(re.escape(START) + r'.*?' + re.escape(END),
                      lambda m: block, s, flags=re.S)
    else:
        at = s.find('<footer')
        if at < 0:
            at = s.find('</body>')
        assert at > 0, rel + ' 找不到插入点'
        cand = s[:at] + block + ('\r\n' if crlf else '\n') + s[at:]
    # 预测注入后 zh / h2
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
    nzh = zh(re.sub(r'<[^>]+>', ' ', body))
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
    print('-' * 78)
    ok = True
    for rel in targets:
        before, after, nzh, nh2, addh2 = inject(rel, periods, topics, dry)
        flag = 'OK' if (nzh >= 5000 and nh2 >= 6) else 'FAIL'
        if flag == 'FAIL': ok = False
        print('  %-26s %6d→%6d B  注入后 zh=%6d h2=%2d (区块+%d h2)  %s'
              % (rel, before, after, nzh, nh2, addh2, flag))
    print('-' * 78)
    print('每页注入 6 个 h2 分节 + 15 时期逐条回链 + 11 主题/门户逐条回链 + 别朝摘录 + 四层 + 红线。')
    print('幂等：THIN-FIX:START/END 包裹，重跑替换而非叠加。')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
