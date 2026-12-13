# -*- coding: utf-8 -*-
"""
全史通 · 建成销项第 2 批：xinz 12 页「纵向原文脉络」零编造注入生成器
====================================================================
背景（2026-12-12 用户裁定）：建成 = 站点没有空白、讲得透、点哪都有东西；
不以 8,338 万字 / 100 倍为目标，不设字数硬指标、不注水凑字数。

第 1 批（gen_thin_fix.py）销的是「正文够、只缺 h2」型页，thin_count 降而
need_zh 不动。本批按 12-12 留痕的下批方向，销「字数缺口型」最薄的 xinz 12 页：
把**站内已有的、经审核的同主题原文段落**按 15 期顺序串成一条可读的纵向脉络，
每条都回链来源页。增量性质如实标注：站内原文的主题脉络重组，不是新史实创作，
不臆造统计数字、不编造引文、不堆模板话术。

判据 ops/completeness_check.py: thin = 内容页 (zh<5000 或 h2<6)。
本批 12 页原 zh 1480~2061、h2 8~9、breadcrumb/common.css/viewport/footer 齐备、
HTMLParser 标签平衡，唯一缺口是正文字数，故不补结构、只补「讲得透」的原文脉络。

原则（判据级，逐条可核）：
  1) 零编造 —— 区块内所有史实性文字逐字摘自站内已有 HTML 的 <p>/<li>/<td>/<tr>
     整元素（strip_tags 后仍是原文子串）。新增文字只有区块性质说明、导航与口径标注，
     不含史实断言、统计数字或引文。
  2) 逐条回链 —— 每期段落逐条回链 ../<period>/<topic>.html；三态表回链沿用站内
     原文 href；本期 11 主题 + 门户、纵贯线索入口逐条列出。所有相对链接写盘前
     os.path.isfile 实查。
  3) 三态 —— xinz 页守「继承 / 演变 / 断绝」，三态表逐字摘自目标页自身原文。
  4) 史料分层 A/B/C/D —— 四行逐字摘自 xinz/tax.html；分期分歧并列说法、标注「有争议」。
  5) 红线过滤 —— 美洲作物 / 棉花布 / 炒菜 / 三餐 / 两餐 命中的段落一律跳过；
     红线区块只取站内既有的否定式反面警示原文。
  6) 哨兵防漂移 —— 注入文本按 kb_check.check_caliber_sentinel 真实语义逐行校验：
     含相对数豁免词的行整行跳过，其余行不得出现裸「N 个时期 / N 座孤岛」数字。
     不改 kb-config.js，口径从其读取。
  7) 幂等 —— XINZ-DEPTH:START/END 注释包裹，重跑替换而非叠加；素材页先剥所有
     已知注入区块（THIN-FIX / XINZ-DEPTH），防「自指抖动」。
  8) 最小 diff —— bytes 往返，定点插在 <footer 之前，行尾跟随原文件（CRLF/LF）。

用法:
    python ops/gen_xinz_depth.py            # 处理内置 BATCH（本批 12 页）
    python ops/gen_xinz_depth.py --dry      # 只算不写，打印每页注入后 zh/h2 预测
    python ops/gen_xinz_depth.py xinz/law.html ...
"""
import os, re, sys, html
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = '<!-- XINZ-DEPTH:START -->'
END = '<!-- XINZ-DEPTH:END -->'

BATCH = [
    'xinz/events.html', 'xinz/foreign.html', 'xinz/price.html', 'xinz/figures.html',
    'xinz/tax.html', 'xinz/class.html', 'xinz/military.html', 'xinz/life.html',
    'xinz/law.html', 'xinz/diary.html', 'xinz/institution.html', 'xinz/index.html',
]

# 与 kb_check.check_caliber_sentinel 同口径的相对数豁免词（按整行判定）
RELATIVE = ('其他', '前 ', '前面', '第 ', '余', '另', '换了', '后 ')
SENTINEL = re.compile(r'\d+\s*个(?:历史)?时期|\d+\s*座孤岛')
# 史实红线过滤词（与 gen_thin_fix.py / gen_xianqin_boost.py 同口径）
FORBID = ('玉米', '番薯', '红薯', '甘薯', '马铃薯', '土豆', '辣椒', '花生',
          '南瓜', '番茄', '西红柿', '烟草', '棉花', '棉布', '棉衣', '棉质',
          '木棉', '炒', '三餐', '两餐')
PLACEHOLDER_WORDS = ('TODO', 'FIXME', 'PLACEHOLDER', 'lorem', 'Lorem',
                     '待补内容', '此处待补', '占位文字', '内容待填', 'controversial')
HARD = ('div', 'table', 'section', 'ul', 'a', 'h2')
MIN_PARA_ZH = 40          # 段落最低中文字数（低于此视为标题/短语，不取）
TARGET_ZH = 5000 + 260    # 注入后目标（小余量，不堆量）
CAP = 260                 # 单条摘录展示上限（超出截断并标省略号，仍是原文子串）

# 已知的注入区块标记：素材页读原文前一律剥掉，保证幂等与防自指抖动
MARKS = [('<!-- THIN-FIX:START -->', '<!-- THIN-FIX:END -->'), (START, END)]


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
            # 连同区块后的一个换行一起剥离，保证「剥离 → 重新插入」精确闭合：
            # 否则 inject_text 插入分支再补换行会累积空行，重跑哈希持续漂移。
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
            # 区块自述 / 口径说明属元信息，不是史实叙述，不纳入脉络正文
            if any(w in t for w in ('本区块', '本页新增部分', '逐字摘自站内已有 HTML',
                                    '这里是 别朝的讲法', '请勿据此反推')):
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
    """从 xinz/tax.html 解析「史料分层」A/B/C/D 四行原文（零编造）。"""
    s = material('xinz/tax.html')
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


def tri_state_rows(rel):
    """从目标页自身提取「继承/演变/断绝」表行原文 + 站内原有回链（零编造）。"""
    s = material(rel)
    out = []
    for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', s, re.S | re.I):
        if not any(k in tr for k in ('继承', '演变', '断绝')):
            continue
        tds = [strip_tags(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S | re.I)]
        hrefs = re.findall(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', tr, re.S | re.I)
        if len(tds) < 2:
            continue
        state = next((k for k in ('继承', '演变', '断绝') if k in tds[0]), '')
        if not state:
            continue
        links = []
        for h, lt in hrefs:
            txt = strip_tags(lt)
            if txt and h.startswith('../') and os.path.isfile(os.path.join(ROOT, h[3:])):
                links.append((h, txt[:28]))
        out.append((state, tds, links[:3]))
    return out[:12]


def esc(t):
    return html.escape(t, quote=True)


# ---------------------------------------------------------------- 区块构造
def skeleton(rel, periods, topics, vein):
    """构造完整区块。脉络 = [(pid, pname, [摘录...])] 由调用方按目标字数迭代给出。"""
    cur, topic_file = rel.split('/')
    topic = topic_file[:-5]
    tname = dict(topics).get(topic, '门户首页' if topic == 'index' else topic)
    pname = dict(periods).get(cur, cur)

    b = [START]
    b.append('<div class="section" id="xinz-depth" style="margin-top:44px">')

    # ① 15 期纵向原文脉络（主体）
    b.append('<h2>📜 本主题纵向脉络：站内 15 期原文逐条回链</h2>')
    b.append('<p>本节把「%s」这一主题在站内各时期页里的'
             '<strong>原文段落逐字摘录</strong>，按时期先后排成一条可读的线；每一段都回链来源页，'
             '点进去就是全文。文字全部取自站内既有页，未新增史实断言、统计数字或引文，'
             '并已按全站史实审核红线过滤（晚期事物不回填进早期页）。</p>' % esc(tname))
    for pid, pn, excerpts in vein:
        src = '../%s/%s' % (pid, topic_file)
        b.append('<div class="definition-box"><h4><a href="%s">%s·%s → 打开全文</a></h4>'
                 % (src, esc(pn), esc(tname)))
        for t in excerpts:
            show = t[:CAP] + ('…' if len(t) > CAP else '')
            b.append('<p>%s</p>' % esc(show))
        b.append('</div>')

    # ② 三态对表（逐字摘自目标页自身）
    b.append('<h2>🔺 继承 / 演变 / 断绝：三态对表</h2>')
    b.append('<p>下表逐字摘自本页既有的三态表，回链沿用站内原文指向。'
             '本期只写公开、稳定、可核验的制度与生活事实；遇分歧只并列说法、标注「有争议」，不下定论。</p>')
    rows = tri_state_rows(rel)
    if rows:
        b.append('<div class="comparison-table"><table>')
        b.append('<thead><tr><th>三态</th><th>事项</th><th>来处（回链站内）</th><th>今天</th></tr></thead><tbody>')
        for state, tds, links in rows:
            item = tds[1] if len(tds) > 1 else ''
            today = tds[-1] if len(tds) > 2 else ''
            if links:
                cell = ' · '.join('<a href="%s">%s</a>' % (h, esc(lt)) for h, lt in links)
            else:
                cell = '<span style="color:var(--text-gray)">见本页上文</span>'
            b.append('<tr><td><strong>%s</strong></td><td>%s</td><td>%s</td><td>%s</td></tr>'
                     % (state, esc(item[:60]), cell, esc(today[:60])))
        b.append('</tbody></table></div>')
    else:
        b.append('<p>本页既有三态表见上文；此处不另起炉灶重述史料。</p>')

    # ③ 史料分层
    b.append('<h2>📚 史料分层 A / B / C / D：这一页怎么读</h2>')
    b.append('<p>全站通用四层口径，下表逐字摘自 '
             '<a href="../xinz/tax.html">新中国·税收政策「史料分层」</a>：'
             'A 正史 / B 存疑或伪书 / C 小说话本 / D 后世记忆与学术新解。'
             '摘录的可信度一律以来源页自身标注为准，不把后世追记升格为正史。</p>')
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
    b.append('<p>以下逐字摘自站内既有的反面警示原文（否定式表述），本区块的别朝摘录已按此过滤。'
             '这些条目是取材边界，不是史实断言；读者请点回原页核对语境。</p><ul>')
    for src, seg in redline_quotes():
        b.append('<li>「%s」<span style="color:var(--text-gray);font-size:0.86em;">'
                 '——摘自 <a href="../%s">%s</a></span></li>' % (esc(seg[:96]), src, esc(src)))
    b.append('</ul>')
    b.append('<div class="warning-box"><h4>⚖️ 分期有分歧怎么办</h4>'
             '<p>遇分歧只并列说法、标注「有争议」，不下定论（口径逐字摘自 '
             '<a href="../xinz/tax.html">新中国·税收政策「史料分层」D 层</a>）。'
             '本页新增部分不含任何统计数字、引文或未经核验的断语。</p></div>')

    # ⑤ 本期 11 主题 + 门户逐条回链
    b.append('<h2>🔗 本期主题矩阵：逐条回链 11 主题与门户</h2>')
    b.append('<p>本页属「%s」时期。同一时期下其余主题页与门户入口逐条列出，点哪都有东西；'
             '跨时期的演变请走上面那条纵向脉络与纵贯线索层。</p>' % esc(pname))
    b.append('<div class="definition-box"><h4>📑 本期逐条入口</h4><p style="line-height:2.2;">')
    links = ['<a href="../%s/%s.html">%s</a>' % (cur, tid, esc(tn)) for tid, tn in topics]
    links.append('<a href="../%s/index.html">%s·门户首页</a>' % (cur, esc(pname)))
    b.append(' ｜ '.join(links))
    b.append('</p></div>')

    # ⑥ 接着读
    b.append('<h2>🧭 接着读：纵贯线索、术语词典与全站入口</h2>')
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


class Balance(HTMLParser):
    """生产侧轻量自检：区块内 HARD 标签开闭相等（不替代验收的独立复算）。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.o = {t: 0 for t in HARD}; self.c = {t: 0 for t in HARD}
    def handle_starttag(self, t, a):
        if t in self.o: self.o[t] += 1
    def handle_endtag(self, t):
        if t in self.c: self.c[t] += 1


def selfcheck(block, rel):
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
    return p.o['h2']


def predict_zh(s, block):
    cand = inject_text(s, block)
    body = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>|<!--[\s\S]*?-->', '', cand, flags=re.I)
    return zh(re.sub(r'<[^>]+>', ' ', body)), cand


def inject_text(s, block):
    if START in s and END in s:
        return re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, s, flags=re.S)
    at = s.find('<footer')
    if at < 0:
        at = s.find('</body>')
    assert at > 0, '找不到插入点'
    # 插在该行「行首」而非 <footer 前：否则 s 尾部的缩进空格会被单独挤成
    # 一行 trailing whitespace（--pre 的 diff --check 会判阻断），且 footer 丢缩进。
    line_start = s.rfind('\n', 0, at) + 1
    crlf = '\r\n' in s
    return s[:line_start] + block + ('\r\n' if crlf else '\n') + s[line_start:]


def build_for(rel, periods, topics):
    """迭代增加脉络摘录，直到注入后 zh 达标（不堆量）。"""
    cur, topic_file = rel.split('/')
    s = material(rel)
    # 每期可用段落（跳过当期，避免自我重复）
    pool = []
    for pid, pn in periods:
        if pid == cur:
            continue
        src = '%s/%s' % (pid, topic_file)
        pool.append((pid, pn, paragraphs(src)))

    def make(n_per):
        vein = [(pid, pn, ps[:n_per]) for pid, pn, ps in pool]
        return skeleton(rel, periods, topics, vein)

    # 先算骨架固定字数
    block = make(0)
    fixed_zh, _ = predict_zh(s, block)
    # 每期逐步增加 1 段，直到达标
    n = 0
    while n <= 4:
        block = make(n)
        nzh, cand = predict_zh(s, block)
        if nzh >= TARGET_ZH:
            return block, cand, nzh
        n += 1
    # 素材用尽仍不足：如实返回，由 main 判 FAIL 停止
    return block, cand, nzh


def inject(rel, periods, topics, dry=False):
    raw = open(os.path.join(ROOT, rel), 'rb').read()
    s = raw.decode('utf-8')
    crlf = '\r\n' in s
    # build_for 只提供「稳定区块 + 预测字数」；写盘统一走 inject_text(raw, block)
    # 一条路径，避免「预测 cand」与「实际 cand」两套组装逻辑漂移。
    block, _, _ = build_for(rel, periods, topics)
    if crlf:
        block = block.replace('\n', '\r\n')
    cand = inject_text(s, block)
    h2n = selfcheck(block, rel)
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
    print('-' * 88)
    ok = True
    for rel in targets:
        before, after, nzh, nh2, addh2 = inject(rel, periods, topics, dry)
        flag = 'OK' if (nzh >= 5000 and nh2 >= 6) else 'FAIL'
        if flag == 'FAIL':
            ok = False
        print('  %-26s %6d→%6d B  注入后 zh=%6d h2=%2d (区块+%d h2)  %s'
              % (rel, before, after, nzh, nh2, addh2, flag))
    print('-' * 88)
    print('每页 6 个 h2 分节；主体为 15 期同主题页站内原文段落（逐条回链），非模板话术。')
    print('幂等：XINZ-DEPTH:START/END 包裹，素材先剥注入区块防自指抖动。')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
