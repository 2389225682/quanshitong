# -*- coding: utf-8 -*-
"""
全史通 · 先秦 11 个主题页「别朝对照」零编造扩充生成器
======================================================
问题：xianqin/ 下 11 个主题页只有 6~11KB，是全站最薄的欠账；index.html 已有
      「本朝速查」，但主题页本身没有跨朝对照的抓手。

做法：把「同一主题」在其他 13 个古代时期（秦—民国）的既有页面，按
      「章节目录 + 原文摘录」摊开，构成「先秦这一主题在别朝的对照 / 演变」。
      每条都标明来源朝代并点回全文。参考 ops/gen_index_boost.py 的幂等做法。

原则（判据级）：
  1) 零编造 —— 表格里每个「章节」「要点」都逐字摘自站内已有 HTML
     （strip_tags 归一化后的子串），不新写任何史实；新增的非史实文字只有
     区块性质说明、导航与红线标注，不含任何史实断言。
  2) 红线过滤 —— 含美洲作物 / 棉花布 / 炒菜 / 三餐 / 两餐 等词的摘录与章节
     一律不收录，使先秦页新增文本不含这些词；原页已有的「反面警示清单」
     （明确写「先秦都不存在」）原样保留、一个字节不动。
  3) 史料分层 —— 明确全站 A/B/C/D 四层口径（见 atlas/glossary.html），摘录
     的文体与可信度一律以来源页自身标注为准；「场景还原 / 穿越日记」一类
     文学性叙述只作阅读线索，不把 C 层小说话本、后世追记升格为 A 层正史。
  4) 幂等 —— XIANQIN-BOOST:START/END 注释包裹，重跑替换而非叠加。
  5) 最小 diff —— bytes 往返，定点插入 <footer 之前，保留原文件行尾。
  6) 自适应 —— 按 25KB 目标自动调整每个时期收录的章节数，不盲目堆长度。

用法:
    python ops/gen_xianqin_boost.py                  # 处理全部 11 个主题页
    python ops/gen_xianqin_boost.py class law       # 指定主题
    python ops/gen_xianqin_boost.py --verify        # 从生成后的 HTML 用 HTMLParser
                                                   # 独立复算摘录命中率 / 回链坏链
"""
import os
import re
import sys
import html
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = 25 * 1024
CAP = 170                      # 每条摘录最多保留的字数（截断后仍是站内原文子串）
START = '<!-- XIANQIN-BOOST:START -->'
END = '<!-- XIANQIN-BOOST:END -->'

TOPICS = [
    ('class', '👥', '社会阶级'), ('diary', '📔', '穿越体验'),
    ('events', '📅', '历史大事记'), ('figures', '👤', '关键人物'),
    ('foreign', '🌐', '对外关系'), ('institution', '🏛️', '国家机构'),
    ('law', '📜', '法律制度'), ('life', '🏘️', '百姓生活'),
    ('military', '⚔️', '军政制度'), ('price', '🪙', '物价参考'),
    ('tax', '💰', '税收政策'),
]

# 先秦之外的 13 个古代时期（与 ops/gen_period.py 的 PERIODS 前 14 项去掉 xianqin 一致）
SOURCES = [
    ('qin', '秦朝'), ('han', '汉朝'), ('sanguo', '三国'), ('jin', '晋朝'),
    ('nanbeichao', '南北朝'), ('sui', '隋朝'), ('tang', '唐朝'),
    ('wudai', '五代'), ('song', '宋朝'), ('yuan', '元朝'),
    ('ming', '明朝'), ('qing', '清朝'), ('minguo', '民国'),
]

# 项目史实审核红线：这些词不得作为「先秦已有」出现在本区块的新增文本里。
# 命中即跳过该章节，改用同页其它章节（先秦页原有的反面警示清单不受此约束）。
FORBID = [
    '玉米', '番薯', '红薯', '甘薯', '马铃薯', '土豆', '辣椒', '花生',
    '南瓜', '番茄', '西红柿', '烟草', '棉花', '棉布', '棉衣', '棉质',
    '木棉', '炒', '三餐', '两餐',
]

# 「要点摘录」的质量过滤：明显的文学性虚构叙述 / 评价性表述 / 夸张统计数字
# 不作为对照要点（它们仍是站内原文，但不适合当「这一主题怎么讲」的索引）。
# diary 主题本身是穿越日记体裁，允许第一人称文学性叙述，仍滤评价与夸张统计，
# 并在页面里额外标注该体裁性质，避免读者把话本当史实。
WEAK_FICTION = [
    '我叫', '我穿越', '一觉醒来', '我发现自己', '虚构的故事', '场景还原',
    '假如你是', '想象一下', '让我们跟随', '以上就是我', '我认得', '我下意识',
]
WEAK_EVAL = [
    '地狱般', '没有之一', '上等', '明显改善', '最繁华', '世界上最大',
    '骤降', '苦不堪言', '无与伦比', '堪称', '翻天覆地', '举世', '辉煌',
    '伟大', '优越', '明显', '显著',
]
STATS_RE = re.compile(r'\d+\s*[万亿%％]|\d{2,}\s*平方公里|(?:人口|面积)[^。；]{0,10}\d')


def strip_tags(t):
    t = re.sub(r'<script\b.*?</script>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<style\b.*?</style>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


def zh(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


def bad(word):
    return any(w in word for w in FORBID)


def weak(word, fiction_ok=False):
    """判断某段站内原文是否不适合做「对照要点」（评价 / 夸张统计 / 文学性虚构）。"""
    if STATS_RE.search(word):
        return True
    if any(w in word for w in WEAK_EVAL):
        return True
    if not fiction_ok and any(w in word for w in WEAK_FICTION):
        return True
    return False


def extract(path, fiction_ok=False):
    """返回 (可收录章节列表 [(标题, 原文摘录)], 全页中文字数, 分节标签)。

    标题与摘录均为 strip_tags 后的站内原文；摘录优先取该节首个够长、且不含
    红线敏感词的 <p>，否则退到 <li>/<td>（表格多为制度性内容），再不行跳过。
    """
    s = open(path, 'rb').read().decode('utf-8', 'replace')
    tag = 'h2' if len(re.findall(r'<h2\b', s, re.I)) >= 3 else 'h3'
    parts = re.split(r'(<%s\b[^>]*>.*?</%s>)' % (tag, tag), s, flags=re.S | re.I)
    out = []
    for i in range(1, len(parts), 2):
        title = strip_tags(parts[i])
        body = parts[i + 1] if i + 1 < len(parts) else ''
        # 最后一节的 body 会带上 footer / 页脚导航，截断到 footer 之前更干净
        f = body.find('<footer')
        if f >= 0:
            body = body[:f]
        if not title or bad(title) or weak(title, fiction_ok):
            continue
        ps = [strip_tags(x) for x in re.findall(r'<p\b[^>]*>(.*?)</p>', body, re.S | re.I)]
        # 遍历该节所有 <p>，跳过红线词 / 评价 / 夸张统计 / 文学性虚构段落，
        # 优先取概述性、制度性文字；仍全部来自站内原文。
        cand = next((x for x in ps if len(x) >= 40 and not bad(x)
                     and not weak(x, fiction_ok)), None)
        if cand is None:
            lis = [strip_tags(x) for x in re.findall(r'<li\b[^>]*>(.*?)</li>', body, re.S | re.I)]
            tds = [strip_tags(x) for x in re.findall(r'<td\b[^>]*>(.*?)</td>', body, re.S | re.I)]
            pool = [x for x in lis + tds if len(x) >= 15 and not bad(x)
                    and not weak(x, fiction_ok)]
            cand = max(pool, key=len) if pool else None
        if not cand:
            continue
        out.append((title, cand))
    return out, zh(strip_tags(s)), tag


def collect(topic):
    """一次性抽取 13 个来源页，供多个 limit 复用。"""
    data = []
    fiction_ok = (topic == 'diary')       # 穿越日记体裁本就是第一人称文学叙述
    for pid, pname in SOURCES:
        f = os.path.join(ROOT, pid, topic + '.html')
        chapters, nzh, tag = extract(f, fiction_ok=fiction_ok)
        data.append((pid, pname, chapters, nzh, tag))
    return data


def build_boost(topic, ic, nm, data, limit):
    b = [START]
    b.append('<div class="section" id="xq-boost">')
    b.append('<h2>🧭 别朝对照：%s在另外 13 个古代时期怎么讲</h2>' % nm)
    b.append('<div class="definition-box">')
    b.append('<h4>📝 这一块是什么（请先读这段）</h4>')
    b.append('<p>本区块把<strong>其他 13 个古代时期（秦—民国）同一主题的既有页面</strong>按'
             '「章节目录 + 原文摘录」摊开，用来看一个主题在不同朝代怎么讲、怎么变，并给出检索线索。'
             '<strong>表格里的每一个字都逐字摘自站内已有 HTML，不新增任何未经核验的史实</strong>；'
             '每一条都标明来源朝代、可点回全文。这里是<strong>别朝的讲法与演变线索，'
             '不是先秦本朝史实</strong>，请勿据此反推先秦已有后世的制度或器物。</p>')
    b.append('<p>史料分层沿用全站四层口径（见 <a href="../atlas/glossary.html">术语词典·史料四层</a>）：'
             '🟢 A 正史 / 🟡 B 存疑或伪书 / 🟠 C 小说话本 / 🔵 D 后世记忆与学术新解。'
             '摘录的文体与可信度<strong>一律以来源页自身的「🔍 史料分层」标注为准</strong>；'
             '来源页里「场景还原 / 穿越日记」一类文学性叙述只作阅读线索，'
             '<strong>不作史实引用</strong>；本站不把小说话本、后世追记升格为正史。</p>')
    if topic == 'diary':
        b.append('<p>本主题补充说明：别朝的「穿越体验」页普遍采用<strong>第一人称穿越日记</strong>体裁，'
                 '下列摘录多为文学性叙述，只是<strong>同体裁的对照阅读线索</strong>，不是史实记录，'
                 '更不代表先秦本朝状况；史实核对请以来源页自身的「🔍 史实核对」与「🔍 史料分层」区块为准。</p>')
    b.append('</div>')
    b.append('<div class="definition-box">')
    b.append('<h4>📑 页内目录（点朝代直达）</h4>')
    toc = ' ｜ '.join('<a href="#xq-boost-%s">%s</a>' % (pid, pname) for pid, pname in SOURCES)
    b.append('<p style="line-height:2.2;">%s</p>' % toc)
    b.append('</div>')

    total_rows = 0
    for pid, pname, chapters, nzh, tag in data:
        rel = '../%s/%s.html' % (pid, topic)
        b.append('<div class="section" id="xq-boost-%s" data-src="%s">' % (pid, rel))
        b.append('<h3>🏷️ %s · <a href="%s">打开《%s》全文 →</a></h3>' % (pname, rel, nm))
        picked = chapters[:limit]
        b.append('<p style="color:var(--text-gray);font-size:0.9em;">该页约 %s 中文字 · 共 %d 个章节 · '
                 '此处列前 %d 章 · 目录与摘录均逐字取自站内原文（非先秦本朝史实）</p>'
                 % (format(nzh, ','), len(chapters), len(picked)))
        if picked:
            b.append('<div class="comparison-table"><table>')
            b.append('<thead><tr><th style="width:34%">章节（站内原文标题）</th>'
                     '<th>要点（站内原文摘录）</th></tr></thead><tbody>')
            for title, summary in picked:
                s = summary[:CAP] + ('…' if len(summary) > CAP else '')
                b.append('<tr data-row="excerpt"><td><strong>%s</strong></td><td>%s</td></tr>'
                         % (html.escape(title), html.escape(s)))
            b.append('</tbody></table></div>')
            total_rows += len(picked)
        else:
            b.append('<p style="color:var(--text-gray);font-size:0.9em;">该页这一主题的段落'
                     '未通过本站史实红线词过滤（含后世器物 / 作物 / 餐制等表述）或过短，'
                     '本区块不收录摘录，请点回全文阅读。</p>')
        b.append('<p style="font-size:0.88em;"><a href="%s">→ 读《%s》全文</a> ｜ '
                 '<a href="#xq-boost">↑ 回到对照目录</a></p>' % (rel, nm))
        b.append('</div>')

    b.append('<div class="tip-box"><h4>💡 怎么用这一块</h4><p>想看某个制度 / 事件 / 物价在别朝'
             '怎么讲，先按朝代定位，再点进全文；术语口径查 <a href="../atlas/glossary.html">术语词典</a>，'
             '跨朝代的系统演变请走 <a href="../atlas/index.html">纵贯线索层</a>。'
             '先秦本朝的正文、面包屑与「🔍 史料分层」仍在上方，本区块只是附在页尾的对照索引。</p></div>')
    b.append('</div>')
    b.append(END)
    return '\n'.join(b), total_rows


def inject(topic, ic, nm):
    p = os.path.join(ROOT, 'xianqin', topic + '.html')
    raw = open(p, 'rb').read()
    s = raw.decode('utf-8')
    eol = '\r\n' if '\r\n' in s[:3000] else '\n'
    data = collect(topic)
    chosen = None
    for limit in (2, 3, 4, 5, 6, 8, 10, 14):
        boost, rows = build_boost(topic, ic, nm, data, limit)
        if eol != '\n':
            boost = boost.replace('\n', eol)
        if START in s and END in s:
            cand = re.sub(re.escape(START) + r'.*?' + re.escape(END),
                          lambda m: boost, s, flags=re.S)
        else:
            at = s.find('<footer')
            if at < 0:
                at = s.find('</body>')
            assert at > 0, topic + ' 找不到插入点'
            # 插到 footer 所在行的【行首】之前，使原 footer 行（含缩进）一个字节不动，
            # diff 表现为纯新增、零删除；不要插在 <footer 标签前把该行缩进"借走"。
            line_start = s.rfind('\n', 0, at) + 1
            cand = s[:line_start] + boost + eol + s[line_start:]
        size = len(cand.encode('utf-8'))
        if size >= TARGET or limit == 14:
            chosen = (cand, size, limit, rows)
            break
    assert chosen
    out, size, limit, rows = chosen
    open(p, 'wb').write(out.encode('utf-8'))       # bytes 往返，保留原文件行尾
    return len(raw), size, limit, rows


# ---------------------------------------------------------------------------
# 独立复算：只用 HTMLParser 从【生成后的 HTML】反解，不信任生成器的内存数据
# ---------------------------------------------------------------------------
class BoostParser(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.src = None
        self.cur_row = None
        self.in_cell = False
        self.buf = []
        self.rows = []            # (data-src, [单元格文本...])
        self.links = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if 'data-src' in d:
            self.src = d['data-src']
        if tag == 'a' and 'href' in d:
            self.links.append(d['href'])
        if tag == 'tr':
            self.cur_row = [] if d.get('data-row') == 'excerpt' else None
        if tag in ('td', 'th') and self.cur_row is not None:
            self.in_cell = True
            self.buf = []

    def handle_data(self, data):
        if self.in_cell:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.in_cell:
            self.cur_row.append(''.join(self.buf))
            self.in_cell = False
        if tag == 'tr' and self.cur_row is not None:
            self.rows.append((self.src, self.cur_row))
            self.cur_row = None


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def link_ok(page, href):
    if href.startswith(('http://', 'https://', 'mailto:', '#', 'javascript:')) or not href.strip():
        return True
    tgt = href.split('#')[0].split('?')[0]
    if not tgt:
        return True
    full = os.path.normpath(os.path.join(ROOT, os.path.dirname(page), tgt))
    return os.path.isfile(full)


def verify():
    print('独立复算（HTMLParser 从生成后的 HTML 反解，不读生成器内存）')
    print('=' * 78)
    g_hit = g_tot = g_bad = 0
    for topic, ic, nm in TOPICS:
        page = 'xianqin/%s.html' % topic
        s = open(os.path.join(ROOT, page), 'rb').read().decode('utf-8')
        p = BoostParser()
        p.feed(s)
        hit = tot = 0
        misses = []
        src_cache = {}
        for src, cells in p.rows:
            key = os.path.normpath(os.path.join(ROOT, 'xianqin', src))
            if key not in src_cache:
                src_cache[key] = strip_tags(open(key, 'rb').read().decode('utf-8', 'replace'))
            st = src_cache[key]
            for cell in cells:
                c = norm(cell)
                if c.endswith('…'):          # 截断附的省略号不是站内原文，剥离后比对
                    c = c[:-1]
                if not c:
                    continue
                tot += 1
                if c in st:
                    hit += 1
                else:
                    misses.append((src, c[:60]))
        badlinks = [h for h in p.links if not link_ok(page, h)]
        size = os.path.getsize(os.path.join(ROOT, page))
        g_hit += hit
        g_tot += tot
        g_bad += len(badlinks)
        print('  %-12s %6d B  摘录 %3d/%3d %s  回链 %3d 条 坏链 %d'
              % (topic, size, hit, tot, 'OK' if hit == tot else '未全中',
                 len(p.links), len(badlinks)))
        for m in misses[:4]:
            print('       未命中：%s → %s' % m)
        for h in badlinks[:4]:
            print('       坏链：%s' % h)
    print('=' * 78)
    print('合计：摘录逐字命中 %d / %d ；回链坏链 %d' % (g_hit, g_tot, g_bad))
    return 0 if (g_tot and g_hit == g_tot and g_bad == 0) else 1


def main():
    if '--verify' in sys.argv:
        return verify()
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    todo = [t for t in TOPICS if t[0] in args] if args else TOPICS
    print('处理 %d 个先秦主题页（目标 %d B）' % (len(todo), TARGET))
    tb = ta = 0
    for topic, ic, nm in todo:
        before, after, limit, rows = inject(topic, ic, nm)
        tb += before
        ta += after
        print('  %-12s %6d → %6d B  %-6s 扩 %+6d B  每期收录 %d 章 / 摘录 %d 条'
              % (topic, before, after, 'OK' if after >= TARGET else '未达标',
                 after - before, limit, rows))
    print('-' * 78)
    print('合计 %d → %d B，净增 %+d B；重跑可幂等替换 XIANQIN-BOOST 区块。' % (tb, ta, ta - tb))
    print('运行 python ops/gen_xianqin_boost.py --verify 做零编造 / 回链独立复算。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
