# -*- coding: utf-8 -*-
"""
全史通时期门户「本朝速查」生成器
================================
问题：多数时期的 index.html 只是卡片入口，单页 11~24KB，信息密度低。
做法：从该时期已有的 11 个主题页里，提取 h2/h3 章节目录与站内原文首段摘录，
      回填成一个「本朝速查」区块，每条都能点回原页。
原则：零编造 —— 全部文本来自站内已有 HTML，不新写史实；链接只指向已存在的页面；
      幂等 —— 用 PERIOD-BOOST 注释标记包裹，重跑替换而非叠加；
      自适应 —— 按 25KB 目标自动调整收录章节数，不盲目堆长度。

用法:
    python ops/gen_index_boost.py                 # 自动处理所有 < 25KB 的时期门户（按大小升序）
    python ops/gen_index_boost.py qing sui       # 指定时期
    python ops/gen_index_boost.py --all          # 全部 15 个时期（xinz 由 gen_period_xz.py 专管，不参与速查回填）
"""
import os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = 25 * 1024
START = '<!-- PERIOD-BOOST:START -->'
END = '<!-- PERIOD-BOOST:END -->'
PERIODS = ['xianqin', 'qin', 'han', 'sanguo', 'jin', 'nanbeichao', 'sui', 'tang',
           'wudai', 'song', 'yuan', 'ming', 'qing', 'minguo']
TOPICS = [
    ('institution', '🏛️', '国家机构'), ('military', '⚔️', '军政制度'),
    ('tax', '💰', '税收政策'), ('law', '📜', '法律制度'),
    ('life', '🏘️', '百姓生活'), ('class', '👥', '社会阶级'),
    ('foreign', '🌐', '对外关系'), ('price', '🪙', '物价参考'),
    ('events', '📅', '历史大事记'), ('figures', '👤', '关键人物'),
    ('diary', '📔', '穿越体验'),
]


def strip_tags(t):
    t = re.sub(r'<script\b.*?</script>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<style\b.*?</style>', ' ', t, flags=re.S | re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


def zh(s):
    return len(re.findall(r'[\u4e00-\u9fff]', s))


def extract(path):
    """返回 (章节列表, 中文字数, 使用的标题标签)。章节 = 标题 + 该节首个 <p> 摘录。"""
    s = open(path, 'rb').read().decode('utf-8', 'replace')
    tag = 'h2' if len(re.findall(r'<h2\b', s, re.I)) >= 3 else 'h3'
    parts = re.split(r'(<%s\b[^>]*>.*?</%s>)' % (tag, tag), s, flags=re.S | re.I)
    out = []
    for i in range(1, len(parts), 2):
        title = strip_tags(parts[i])
        body = parts[i + 1] if i + 1 < len(parts) else ''
        m = re.search(r'<p\b[^>]*>(.*?)</p>', body, re.S | re.I)
        if m:
            summary = strip_tags(m.group(1))
        else:
            # 部分页（尤其先秦）用 <ul><li> / <table><td> 承载正文，没有 <p>。
            # 取其中最长的一条，仍是站内原文，不写新内容。
            cands = [strip_tags(x) for x in re.findall(r'<li\b[^>]*>(.*?)</li>', body, re.S | re.I)]
            if not cands:
                cands = [strip_tags(x) for x in re.findall(r'<td\b[^>]*>(.*?)</td>', body, re.S | re.I)]
            summary = max(cands, key=len) if cands else strip_tags(body)[:150]
        h3s = [strip_tags(x) for x in re.findall(r'<h3\b[^>]*>(.*?)</h3>', body, re.S | re.I)][:3]
        out.append((title, summary, h3s))
    return out, zh(strip_tags(s)), tag


def build_boost(d, limit):
    cap = 100 if limit < 16 else 150
    b = [START]
    b.append('<div class="section" id="period-boost" style="margin-top:50px">')
    b.append('<h2>🧭 本朝速查：11 个主题页讲了什么</h2>')
    b.append('<p>门户页只做入口。下面把本站已有的 11 个主题页按「章节目录 + 原文摘录」摊开，'
             '每一条都能点回全文。<strong>内容全部摘自站内已有页面，不新增未经核验的史实</strong>——'
             '规模变大之后，先把已有的知识连成网络，比逐页注水更划算。</p>')
    toc = ' ｜ '.join('<a href="#boost-%s">%s %s</a>' % (k, ic, nm) for k, ic, nm in TOPICS)
    b.append('<div class="definition-box"><h4>📑 页内目录（点主题直达）</h4>'
             '<p style="line-height:2.2;">%s</p></div>' % toc)
    total_ch = 0
    for k, ic, nm in TOPICS:
        f = os.path.join(ROOT, d, k + '.html')
        if not os.path.exists(f):
            continue
        chapters, nzh, tag = extract(f)
        total_ch += len(chapters)
        b.append('<div class="section" id="boost-%s">' % k)
        b.append('<h3>%s %s · <a href="%s.html">打开全文 →</a></h3>' % (ic, nm, k))
        b.append('<p style="color:var(--text-gray);font-size:0.9em;">本页约 %s 中文字 · 共 %d 个章节，'
                 '此处列前 %d 章 · 目录与摘录均来自站内原文</p>'
                 % (format(nzh, ','), len(chapters), min(limit, len(chapters))))
        b.append('<div class="comparison-table"><table>')
        b.append('<thead><tr><th style="width:36%">章节</th><th>本页要点（摘自站内原文）</th></tr></thead><tbody>')
        for title, summary, h3s in chapters[:limit]:
            s = summary[:cap] + ('…' if len(summary) > cap else '')
            if not s and h3s:
                s = '含小节：' + ' / '.join(h3s)
            b.append('<tr><td><strong>%s</strong></td><td>%s</td></tr>'
                     % (html.escape(title), html.escape(s)))
        b.append('</tbody></table></div>')
        b.append('<p style="font-size:0.88em;"><a href="%s.html">→ 读《%s》全文</a> ｜ '
                 '<a href="#period-boost">↑ 回到速查目录</a></p>' % (k, nm))
        b.append('</div>')
    b.append('<div class="tip-box"><h4>💡 怎么用这一块</h4><p>想找某个具体制度 / 事件 / 物价数字，'
             '先在这里按主题定位，再点进全文；术语口径请查 <a href="../atlas/glossary.html">术语词典</a>，'
             '跨朝代的演变请走 <a href="../atlas/index.html">纵贯线索</a>。</p></div>')
    b.append('</div>')
    b.append(END)
    return '\n'.join(b), total_ch


def inject(d):
    p = os.path.join(ROOT, d, 'index.html')
    raw = open(p, 'rb').read()
    s = raw.decode('utf-8')
    chosen = None
    for limit in (2, 3, 4, 5, 6, 8, 12):
        boost, ch = build_boost(d, limit)
        if START in s and END in s:
            cand = re.sub(re.escape(START) + r'.*?' + re.escape(END),
                          lambda m: boost, s, flags=re.S)
        else:
            at = s.find('<footer')
            if at < 0:
                at = s.find('</body>')
            assert at > 0, d + ' 找不到插入点'
            cand = s[:at] + boost + '\n' + s[at:]
        size = len(cand.encode('utf-8'))
        if size >= TARGET or limit == 24:
            chosen = (cand, size, limit, ch)
            break
    assert chosen
    out, size, limit, ch = chosen
    open(p, 'wb').write(out.encode('utf-8'))   # bytes 往返，保留原文件 CRLF
    return len(raw), size, limit, ch


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--all' in sys.argv:
        periods = PERIODS
    elif args:
        periods = [a for a in args if a in PERIODS]
    else:
        periods = [d for d in PERIODS
                   if os.path.exists(os.path.join(ROOT, d, 'index.html'))
                   and os.path.getsize(os.path.join(ROOT, d, 'index.html')) < TARGET]
        periods.sort(key=lambda d: os.path.getsize(os.path.join(ROOT, d, 'index.html')))
    print('处理 %d 个时期门户（目标 %d B）：%s' % (len(periods), TARGET, ' '.join(periods)))
    for d in periods:
        before, after, limit, ch = inject(d)
        print('  %-11s %6d → %6d B  %-5s  章节上限 %d / 累计 %d 章'
              % (d, before, after, 'OK' if after >= TARGET else '未达标', limit, ch))
    print('完成。重跑可幂等替换 PERIOD-BOOST 区块。')


if __name__ == '__main__':
    main()
