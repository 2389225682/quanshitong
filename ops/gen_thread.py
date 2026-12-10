#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_thread.py — 生成「思想 / 信仰 / 神话」纵贯脉络（数据驱动、幂等）。

设计目标（回应用户「以史通今」与「几条重要脉络」）：
  1. 每条线穿过全部 15 个时期，逐站标注 继承 / 演变 / 断绝，
     并回链站内既有时期页，不另起炉灶重述史料。
  2. 统一模板：结论 → 15 站全景表 → 历代尊崇偏向 → 三个转折 →
     三态小结 → 今天落点 → 史料分层 → 常见误解 → 接着读。
  3. 零编造：所有回链由 ops/kb_check.py 与独立 HTMLParser 复算实查；
     涉及争议的说法标「有争议」，不下定论。
  4. 节奏：先只填 ru 一条做样板（T4），验证后追加其余线（T5）。

用法：python ops/gen_thread.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'atlas')

# 与 kb-config.js 的 THREADS 同源
THREAD_IDS = ['myth', 'ru', 'fa', 'dao', 'fo', 'patronage']
STATES = ('继承', '演变', '断绝')

# 时期显示名（与 kb-config.js PERIODS 一致，生成器内只用于表头显示）
PERIOD_NAMES = {
    'xianqin': '先秦', 'qin': '秦', 'han': '汉', 'sanguo': '三国', 'jin': '晋',
    'nanbeichao': '南北朝', 'sui': '隋', 'tang': '唐', 'wudai': '五代',
    'song': '宋', 'yuan': '元', 'ming': '明', 'qing': '清', 'minguo': '民国',
    'xinz': '新中国'
}
PERIOD_ORDER = ['xianqin', 'qin', 'han', 'sanguo', 'jin', 'nanbeichao', 'sui',
                'tang', 'wudai', 'song', 'yuan', 'ming', 'qing', 'minguo', 'xinz']


def sec(h2, inner):
    return '    <div class="section">\n        <h2>%s</h2>\n%s\n    </div>' % (h2, '\n'.join(inner))


def p(t):
    return '        <p>%s</p>' % t


def box(kind, h4, t):
    return '        <div class="%s">\n            <h4>%s</h4>\n            <p>%s</p>\n        </div>' % (kind, h4, t)


def table(headers, rows):
    h = ''.join('<th>%s</th>' % x for x in headers)
    b = '\n'.join('<tr>' + ''.join('<td>%s</td>' % c for c in r) + '</tr>' for r in rows)
    return ('        <div class="comparison-table">\n        <table>\n'
            '<thead><tr>%s</tr></thead>\n<tbody>\n%s\n</tbody></table>\n        </div>' % (h, b))


def station_rows(t):
    """15 站全景表：时期 / 关键变化 / 三态 / 回链站内页"""
    out = []
    for period, change, state, topic in t['stations']:
        assert period in PERIOD_ORDER, period
        assert state in STATES or state == '—', state
        href = '../%s/%s' % (period, topic)
        assert os.path.isfile(os.path.join(ROOT, period, topic)), href
        mark = '<strong>%s</strong>' % state if state != '—' else '—'
        out.append((PERIOD_NAMES[period], change, mark,
                    '<a href="%s">%s →</a>' % (href, PERIOD_NAMES[period])))
    return table(['时期', '关键变化', '三态', '回链'], out)


def optional_link(href, text, cls=''):
    """目标文件不存在时省略链接，保证任何中间态零坏链。"""
    if not os.path.isfile(os.path.join(OUT, href)):
        return ''
    c = ' class="%s"' % cls if cls else ''
    return '        <a href="%s"%s>%s</a>\n' % (href, c, text)


def nav(t):
    extra = optional_link('thread-patronage.html', '尊崇偏向总表')
    return '''<nav class="nav">
    <a href="index.html" class="logo">🧵 纵贯线索</a>
    <button class="nav-toggle" aria-label="菜单">☰</button>
    <div>
        <a href="index.html">线索总览</a>
        <a href="tax-line.html">赋税两千年</a>
%s        <a href="roadmap.html">扩充路线图</a>
        <a href="../quanshitong.html">全史通门户</a>
        <a href="../index.html">知识库首页</a>
    </div>
</nav>''' % extra


def resolve_thread_links(s):
    """兄弟线尚未上线时，链接降级为「待上线」灰字，保证任何中间态零坏链、也不名实不符。"""
    def repl(m):
        f, text = m.group(1), m.group(2)
        if os.path.isfile(os.path.join(OUT, f)):
            return m.group(0)
        return '<span style="color:var(--text-gray)">%s（待上线）</span>' % text
    return re.sub(r'<a href="(thread-[a-z]+\.html)">([^<]+)</a>', repl, s)


def render(t):
    st = '\n'.join(t['sections'])
    faq = sec('❓ 常见误解，一次说清', [box('warning-box', q, a) for q, a in t['faq']])
    turning = '\n'.join('        <h3>%s</h3>\n%s' % (h, '\n'.join(b)) for h, b in t['turning'])
    today = '\n'.join(p(x) for x in t['today'])
    return resolve_thread_links('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, maximum-scale=5.0, user-scalable=yes">
<title>%s - 全史通·思想与信仰 %s | 飞飞的知识库</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=Noto+Sans+SC:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../common.css">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<div class="progress-bar" id="progressBar"></div>
%s
<div class="container">
    <div class="header">
        <div class="breadcrumb">
            <a href="../index.html">网站首页</a> &gt; <a href="../quanshitong.html">全史通</a> &gt; <a href="index.html">纵贯线索</a> &gt; 思想与信仰 %s %s
        </div>
        <h1>%s %s</h1>
        <p style="color: var(--text-gray); font-style: italic;">%s</p>
        <div style="margin-top:10px;color:var(--text-gray);font-size:0.9em;">🕰️ 一根线穿过 15 个时期　｜　逐站标注 继承 / 演变 / 断绝，每站回链对应时期页</div>
    </div>
    <div class="section">
        <h2>📌 先给结论</h2>
%s
    </div>
    <div class="section">
        <h2>🗺️ 全景表：15 站，每站都回链站内</h2>
%s
    </div>
    <div class="section">
        <h2>👑 历代尊崇偏向</h2>
%s
    </div>
    <div class="section">
        <h2>⚔️ 三个转折点，串起整条线</h2>
%s
    </div>
    <div class="section">
        <h2>🔺 继承 / 演变 / 断绝：三态小结</h2>
%s
    </div>
    <div class="section">
        <h2>🪡 今天落点：它怎么塑造了今天的我们</h2>
%s
    </div>
%s
%s
    <div class="section">
        <h2>🔗 接着读</h2>
        <div class="definition-box">
            <h4>同一组里的其他线</h4>
            <p>%s</p>
            <p><a href="index.html">→ 纵贯线索总览</a>　·　<a href="glossary.html">→ 术语词典</a>　·　<a href="../quanshitong.html">→ 全史通门户</a>　·　<a href="../index.html">→ 知识库首页</a></p>
        </div>
    </div>
    <footer style="text-align:center;padding:30px 0;color:var(--text-gray);font-size:0.85em;">
        飞飞的知识库 · 全史通　｜　思想与信仰纵贯线：争议处标注史料层级，不下定论
    </footer>
</div>
<script src="../common.js"></script>
</body>
</html>''' % (
        t['title'], t['no'], nav(t), t['no'], t['name'], t['icon'], t['title'], t['subtitle'],
        box('definition-box', '📝 一句话总结', t['lead']),
        station_rows(t), '\n'.join(p(x) for x in t['patronage']), turning,
        table(['三态', '在这一条线上的含义'], t['triad']), today, st, faq,
        t.get('siblings', '<a href="index.html">纵贯线索总览</a>')) )


LAYERS = [
    ('A · 传世原典', '《论语》《孟子》《老子》《庄子》《韩非子》《山海经》、佛经译本与历代正史', '一手依据，可直接引原文与篇名；涉及成书年代与作者归属的争议照实标注'),
    ('B · 历代制度文本', '科举条令、官学设置、度牒与寺观管理、祀典与礼制规定', '「尊崇偏向」一节的判断主要依据这一类，避免凭印象下结论'),
    ('C · 后世追记与建构', '纬书、神仙传记、祖师谱系、后世追述的古史系统', '成书距事发较远，含理想化与建构成分，须与 A/B 互证'),
    ('D · 学说与争议', '今古文经学之争、《山海经》性质之争、某些经典作者与年代之争', '属长期学术讨论，本站只并列说法、标「有争议」，不下定论'),
]


def layers_section():
    return sec('🔍 史料分层：哪些能直接引，哪些要打问号', [
        p('思想与信仰线的材料比制度线更复杂：原典、制度文本、后世追记与学术争议叠在一起。'
          '全史通统一按四层标注，读的时候请对号入座。'),
        table(['层级', '来源', '怎么用'], [('<strong>%s</strong>' % a, b, c) for a, b, c in LAYERS])])


THREADS = []

# ============================================================ T4 样板：儒家
THREADS.append({
    'id': 'ru', 'no': '02', 'icon': '📜', 'name': '儒家',
    'title': '从诸子之一到日用伦理：儒家两千年',
    'subtitle': '思想与信仰 02 ｜ 一根线穿过 15 个时期，看「读书人的道理」怎样变成所有人的常识',
    'lead': '儒家最初只是<strong>先秦诸子中的一家</strong>，与道、法、墨、阴阳并列。'
            '它后来成为官学、成为取士标准、又从制度里退出，'
            '但「讲道理、重教化、顾家国」这套语汇留了下来。'
            '所以这条线的答案不是「儒家一直占主导」，而是'
            '<strong>制度地位断绝、日用伦理继承、中间两千年不断演变</strong>。',
    'stations': [
        ('xianqin', '孔子与《论语》：仁、礼、君子、有教无类；孟子言性善、荀子言性恶，先秦已分流', '继承', 'figures.html'),
        ('qin', '秦以法为教、以吏为师，儒家不居官学；焚书一事的具体范围与影响，学界仍有争议', '断绝', 'events.html'),
        ('han', '汉武帝以后立五经博士，儒家由一家之言转为官学；「罢黜百家」的表述与实况学界有讨论', '演变', 'events.html'),
        ('sanguo', '战乱中经学衰微，名教与自然之辩渐起，士人开始重新追问礼法的边界', '演变', 'figures.html'),
        ('jin', '玄学兴盛，以老庄解经，儒道在士人层面深度交融', '演变', 'figures.html'),
        ('nanbeichao', '佛教大盛，儒释道并立与论争成为思想现场，南北学风有别', '演变', 'figures.html'),
        ('sui', '科举创立，以考试选官，经义开始与仕途挂钩', '演变', 'institution.html'),
        ('tang', '《五经正义》统一经义，明经、进士并设；孔庙祀典制度化', '继承', 'institution.html'),
        ('wudai', '武人专政、文教不修，官学体系随政权更迭反复中断', '演变', 'events.html'),
        ('song', '理学兴起，周敦颐、二程、朱熹把「四书」抬到核心；书院与讲学之风大盛', '演变', 'figures.html'),
        ('yuan', '程朱之学被定为科试内容，理学由学派转为取士标准', '继承', 'institution.html'),
        ('ming', '八股取士，四书五经与朱注成为固定范围，官学与科考彻底绑定', '演变', 'class.html'),
        ('qing', '考据学兴而理学仍为官学；清末废科举，经学失去制度依托', '断绝', 'events.html'),
        ('minguo', '读经退出学制，儒学转为学院研究与民间伦理，新思潮并起', '演变', 'events.html'),
        ('xinz', '不再作为取士标准与官学，但作为传统文化与日用伦理被整理、研究与传承', '继承', 'figures.html'),
    ],
    'patronage': [
        '历代对儒家的「尊崇」并不是一条直线，更像<strong>时紧时松的取舍</strong>：'
        '汉立五经博士，是把它抬进官学；唐统一经义、设孔庙祀典，是把它标准化；'
        '宋重文治、理学渐成气候，是把它哲学化；元明把程朱注疏定为科试范围，'
        '是把它与仕途绑死；清一面以理学为官学、一面大兴考据；'
        '到清末废科举，制度性尊崇整体退场。',
        '把这条偏向与 <a href="thread-patronage.html">历朝尊崇偏向总表</a> 对读会更清楚：'
        '同一朝往往同时尊好几家——唐尊道、亦崇佛，元崇藏传佛教而以理学取士，'
        '<strong>「独尊」更多是后世概括，而非每个朝代的实际状态</strong>。',
    ],
    'turning': [
        ('转折一：汉代官学化——从「一家之言」变成「立学设官」', [
            p('先秦儒家靠师徒相传、靠典籍流传；汉代立五经博士、设太学，'
              '第一次把经学与官职、选官连在一起。'
              '这一步决定了此后两千年儒家的命运：<strong>它的兴衰从此与制度绑定</strong>。'
              '见 <a href="../han/events.html">汉朝·历史大事</a>、'
              '<a href="../han/institution.html">汉朝·国家机构</a>。')]),
        ('转折二：宋代理学化——从「章句之学」变成「义理之学」', [
            p('唐以前重注疏、重统一经义；宋以后「四书」上升，'
              '讨论转向心性、理气、格物致知，书院讲学成为新的传播方式。'
              '儒家不再只是一套考试文本，也是一套可以安身立命的哲学。'
              '见 <a href="../song/figures.html">宋朝·关键人物</a>、'
              '<a href="../song/class.html">宋朝·社会阶级</a>。')]),
        ('转折三：清末民初退出制度——从「取士标准」变成「研究对象」', [
            p('科举废、读经退出学制之后，儒家失去了制度载体，'
              '却以另一种方式存活：进入学院研究、进入家风与日常语汇、'
              '进入对传统文化的整理与讨论。'
              '<strong>这是本站把「制度断绝」与「伦理继承」分开列的关键</strong>。'
              '见 <a href="../qing/events.html">清朝·历史大事</a>、'
              '<a href="../minguo/events.html">民国·历史大事</a>、'
              '<a href="../xinz/figures.html">新中国·关键人物</a>。')]),
    ],
    'triad': [
        ('<strong>继承</strong>', '仁、礼、君子、有教无类等语汇；重教、重家风、顾家国的取向'),
        ('<strong>演变</strong>', '由一家之言 → 官学 → 取士标准 → 学院研究与民间伦理，载体换了四次'),
        ('<strong>断绝</strong>', '五经博士、以朱注八股取士、读经入学制等制度性安排整体退出'),
    ],
    'today': [
        '今天没有人靠「通一经」做官，但<strong>「讲道理」「有教无类」「修身」「顾全大局」'
        '这类说法，仍是最普通的汉语</strong>。这就是「塑造了今天的我们」最实在的样子：'
        '制度可以退场，语汇与取向会留下来，进入家教、学校、待人接物的常识里。',
        '按 <a href="../xinz/index.html">新中国·时期首页</a> 的三态口径：'
        '这一页属于「<strong>制度断绝、观念继承</strong>」的典型，'
        '和 <a href="../xinz/law.html">新中国·法律制度</a> 里「礼法关系」那一行正好对上。',
    ],
    'sections': [layers_section()],
    'faq': [
        ('「罢黜百家，独尊儒术」是不是汉代原话？', '这一概括的通行表述与汉代实际政策之间，学界长期有讨论；'
         '本站按史料分层把它标为「有争议」，只说「立五经博士、儒家转为官学」这一可核验的部分。'),
        ('儒家和「儒教」是一回事吗？', '不是。前者指学派、经典与伦理传统，后者涉及是否有宗教性组织与仪轨的讨论，'
         '属 D 层学术争议，本站并列说法、不下定论。'),
    ],
    'siblings': '<a href="thread-myth.html">神话传说</a> · <a href="thread-fa.html">法家</a> · '
                '<a href="thread-dao.html">道家·道教</a> · <a href="thread-fo.html">佛家·佛教</a> · '
                '<a href="thread-patronage.html">尊崇偏向总表</a>',
})


# ============================================================ 神话传说
THREADS.append({
    'id': 'myth', 'no': '01', 'icon': '🐉', 'name': '神话传说',
    'title': '《山海经》与大禹治水：一个「天下」是怎么被想象出来的',
    'subtitle': '思想与信仰 01 ｜ 从山川秩序到古史系统，看神话怎样变成文化符号',
    'lead': '神话传说的价值不在「是不是真的发生过」，而在'
            '<strong>它先给了中国人一套想象世界的方式</strong>：'
            '山川有秩序、洪水可以被治理、天下可以分九州、圣王可以禅让。'
            '这套想象后来进入帝号、祀典、古史、小说与节俗，'
            '到近代被辨伪运动从「信史」里请出去，却作为文化符号完整留了下来。',
    'stations': [
        ('xianqin', '《山海经》成书年代与性质长期有争议（地理书 / 巫书 / 神话集诸说）；大禹治水、九州、禅让等古史叙事成形', '继承', 'events.html'),
        ('qin', '「皇帝」取「三皇五帝」之「皇」「帝」，神话语汇进入最高政治名号', '演变', 'institution.html'),
        ('han', '谶纬与祥瑞之说兴盛；《史记·五帝本纪》把古史传说整理成系统', '演变', 'figures.html'),
        ('sanguo', '乱世中祥瑞、谶语仍见于政治叙事，神话素材继续被借用', '演变', 'events.html'),
        ('jin', '志怪小说兴起（如干宝《搜神记》），神话素材转入叙事文学', '演变', 'figures.html'),
        ('nanbeichao', '佛教故事与中土志怪合流，灵验叙事大量出现', '演变', 'figures.html'),
        ('sui', '统一后整理礼制与祀典，古圣先王祭祀纳入制度', '继承', 'institution.html'),
        ('tang', '传奇小说兴，道教神灵谱系与朝廷祀典交织，神话进一步文学化', '演变', 'figures.html'),
        ('wudai', '分裂时期地方神祠与灵验叙事流行，神话落地为乡土信仰', '演变', 'events.html'),
        ('song', '《太平广记》等类书汇编前代志怪，散落素材被系统保存', '继承', 'figures.html'),
        ('yuan', '戏曲与话本大量取神话题材，叙事走向世俗化与舞台化', '演变', 'figures.html'),
        ('ming', '《西游记》《封神演义》等神魔小说定型，神话人物谱系大众化', '演变', 'figures.html'),
        ('qing', '考据学对古史与《山海经》作辨伪、注释；民间神祠与庙会延续', '演变', 'figures.html'),
        ('minguo', '古史辨运动质疑「三皇五帝」系统，神话从信史转为民俗学、文学研究对象', '断绝', 'events.html'),
        ('xinz', '作为文化遗产、文学与影视素材、地名与节俗符号被整理与传承', '继承', 'figures.html'),
    ],
    'patronage': [
        '历代对神话的态度，可以粗略分成<strong>三种用法</strong>：'
        '一是政治名号与合法性（秦取「皇帝」、汉用谶纬祥瑞）；'
        '二是祀典与礼制（隋唐以下整理古圣先王祭祀）；'
        '三是叙事与娱乐（志怪、传奇、话本、神魔小说、戏曲）。'
        '三种用法常同时存在，只是重心随时代移动。',
        '需要特别说明：本站把「神话作为信史」判为<strong>断绝</strong>，'
        '把「神话作为文化符号」判为<strong>继承</strong>。'
        '近代辨伪并非否定这些故事的价值，而是把它们从史书挪进文学、民俗与文化遗产的位置。'
        '更细的历代取舍见 <a href="thread-patronage.html">尊崇偏向总表</a>。',
    ],
    'turning': [
        ('转折一：秦汉把想象接进制度', [
            p('「皇帝」名号与谶纬祥瑞，是把神话语汇直接接到最高权力与政治合法性上。'
              '这一步让传说不再只是故事，而有了制度后果。'
              '见 <a href="../qin/institution.html">秦朝·国家机构</a>、'
              '<a href="../han/events.html">汉朝·历史大事</a>。')]),
        ('转折二：唐宋把想象收进书与舞台', [
            p('志怪、类书汇编、传奇与话本，把散落的素材整理成可传抄、可演出的文本。'
              '《太平广记》一类类书尤其关键：<strong>保存本身就是一次定型</strong>。'
              '见 <a href="../song/figures.html">宋朝·关键人物</a>、'
              '<a href="../tang/figures.html">唐朝·关键人物</a>。')]),
        ('转折三：近代把想象请出史书', [
            p('古史辨对「三皇五帝」谱系提出系统质疑，'
              '此后神话不再被当作上古实录，而成为民俗学、文学与现代人类学的研究对象。'
              '这一转向也是 <a href="../xinz/figures.html">新中国·关键人物</a> 那页'
              '「大禹由古史叙事转为文化符号」的由来。')]),
    ],
    'triad': [
        ('<strong>继承</strong>', '九州、天下、治水、禅让等词与想象；地名、节俗与「大禹」式文化符号'),
        ('<strong>演变</strong>', '由口传与典籍 → 政治名号与谶纬 → 志怪小说与戏曲 → 文化遗产与影视素材'),
        ('<strong>断绝</strong>', '把神话谱系直接当作上古信史、以谶纬祥瑞干预政治的做法'),
    ],
    'today': [
        '今天说「九州」「天下」「治水」，几乎没人会去考证大禹是否真按那个路线走过，'
        '但<strong>这些词仍然规定着我们怎么想象一片土地、一场灾难和一种责任</strong>。'
        '「大禹治水」在汉语里早就不是一条史料，而是一个关于「人能把泛滥收拾成秩序」的说法。',
        '这正是用户所说「<strong>这些都塑造了今天的我们</strong>」：'
        '不是靠制度强制，而是靠一代代讲故事、编类书、写小说、拍影视，'
        '把一套世界观悄悄放进日常语言。'
        '可对照 <a href="../xinz/foreign.html">新中国·对外关系</a> 里「天下」词汇的存留、'
        '与 <a href="../atlas/glossary.html">术语词典</a> 的相关词条。',
    ],
    'sections': [layers_section()],
    'faq': [
        ('《山海经》到底是地理书还是神话书？', '学界长期有地理书、巫书、神话集、博物志等不同判断，'
         '本站按史料分层标为 D 层争议，并列说法、不下定论。'),
        ('大禹是历史人物还是神话人物？', '两者不宜二选一。本站按「古史叙事」与「文化符号」两层分别讲，'
         '并在 C 层注明后世追记与建构成分。'),
    ],
    'siblings': '<a href="thread-ru.html">儒家</a> · <a href="thread-fa.html">法家</a> · '
                '<a href="thread-dao.html">道家·道教</a> · <a href="thread-fo.html">佛家·佛教</a> · '
                '<a href="thread-patronage.html">尊崇偏向总表</a>',
})

# ============================================================ 法家
THREADS.append({
    'id': 'fa', 'no': '03', 'icon': '⚖️', 'name': '法家',
    'title': '从商鞅到部门法：法家留下了什么，又断在哪里',
    'subtitle': '思想与信仰 03 ｜ 「一断于法」的方向留下，学派与律例体例退出',
    'lead': '法家作为<strong>独立学派</strong>在汉代以后就不再是显学，'
            '但它提出的方向——<strong>规则成文、统一适用、以法为据、按功过赏罚</strong>——'
            '被秦制接住，此后两千年一直嵌在治理框架里。'
            '所以这条线最忌一句「法家亡了」或「法家还在」：'
            '要分开说<strong>学派断绝、方向继承、体例演变</strong>。',
    'stations': [
        ('xianqin', '商鞅重法、申不害重术、慎到重势，韩非集大成；《韩非子》与《商君书》', '继承', 'figures.html'),
        ('qin', '以法为教、以吏为师；县制、统一度量衡与文书行政', '继承', 'law.html'),
        ('han', '汉承秦制而「外儒内法」，法家作为独立学派退场', '断绝', 'law.html'),
        ('sanguo', '乱世重刑名与考课，「唯才是举」带循名责实色彩', '演变', 'figures.html'),
        ('jin', '玄学兴起，刑名之学不居主流，但律令体系延续', '演变', 'law.html'),
        ('nanbeichao', '律学逐步细化，法典编纂在分裂中仍持续', '演变', 'law.html'),
        ('sui', '《开皇律》确立五刑、十恶等框架，为唐律直接先导', '继承', 'law.html'),
        ('tang', '《唐律疏议》集大成，律、令、格、式配套，条文与官定解释合编', '继承', 'law.html'),
        ('wudai', '武人专政，法度随政权更迭反复中断', '演变', 'law.html'),
        ('song', '《宋刑统》与编敕、断例并行，司法程序细化', '演变', 'law.html'),
        ('yuan', '律令体系与习惯法、民族分等并存，体例有变', '演变', 'law.html'),
        ('ming', '《大明律》与《大诰》，律例合编走向成熟', '演变', 'law.html'),
        ('qing', '《大清律例》定型；清末修律引入近代法体系，传统律例体例退出', '断绝', 'law.html'),
        ('minguo', '近代法典体系接续，成文、公开、统一适用的治理方向保留', '演变', 'law.html'),
        ('xinz', '以公开颁行的法典与部门法为依据；法源、程序与约束机制全新', '继承', 'law.html'),
    ],
    'patronage': [
        '秦把法家推到唯一官学的位置，汉以后虽然「独尊儒术」成为通行概括，'
        '实际治理始终离不开秦制留下的<strong>文书、律令、考课与郡县框架</strong>。'
        '后世常被称作「外儒内法」「阳儒阴法」，说的就是这种'
        '<strong>价值话语取儒、运行骨架取法</strong>的组合。',
        '历代「尊法」的方式也因此不同：秦是明推，汉以后是嵌在制度里不明说，'
        '唐以下则体现为把律令格式编得更细、更可查。'
        '把这条线与 <a href="thread-ru.html">儒家线</a>、'
        '<a href="thread-patronage.html">尊崇偏向总表</a> 对读，'
        '能看清「独尊某一学」多半是后世概括，而非历朝实况。',
    ],
    'turning': [
        ('转折一：秦把学说变成国家框架', [
            p('商鞅变法与秦统一，把「一断于法」从主张变成县制、度量衡与文书行政。'
              '这一步是法家影响后世的关键：<strong>不是靠著作流传，而是靠制度固化</strong>。'
              '见 <a href="../qin/law.html">秦朝·法律制度</a>、'
              '<a href="../qin/institution.html">秦朝·国家机构</a>。')]),
        ('转折二：汉以后学派退场、骨架留存', [
            p('「罢黜百家」之后法家不再作为显学被讲授，'
              '但汉承秦制，律令、考课、郡县一样没丢。'
              '<strong>学派断绝与方向继承，在这一站同时发生</strong>。'
              '见 <a href="../han/law.html">汉朝·法律制度</a>、'
              '<a href="../han/institution.html">汉朝·国家机构</a>。')]),
        ('转折三：清末修律换掉整套体例', [
            p('《大清律例》是律例合编的成熟形态，'
              '清末修律引入近代法典体系后，这套体例整体退出：'
              '<strong>方向（成文、公开、统一）还在，编纂方式与法源全换</strong>。'
              '见 <a href="../qing/law.html">清朝·法律制度</a>、'
              '<a href="../minguo/law.html">民国·法律制度</a>、'
              '<a href="../xinz/law.html">新中国·法律制度</a>。')]),
    ],
    'triad': [
        ('<strong>继承</strong>', '规则成文、公开颁行、统一适用、按功过赏罚的方向；文书与考核的技术传统'),
        ('<strong>演变</strong>', '由律令格式 → 律例合编 → 近代法典与部门法，体例换了三轮'),
        ('<strong>断绝</strong>', '法家作为独立学派、以法为教以吏为师、律例合编体例、肉刑与株连类结构'),
    ],
    'today': [
        '今天说「依法」「按程序」「有据可查」，用的是现代法源与程序，'
        '但<strong>「把规则写下来、按统一标准执行」这个方向，可以一路追到商鞅与秦律</strong>。'
        '这也是 <a href="../xinz/law.html">新中国·法律制度</a> 把「成文法、公开颁行」'
        '列为三态表第一项的原因。',
        '反过来，把现代法治直接说成「法家传统的延续」是错的：'
        '<strong>法家以法为君主治国之器，现代法以公开规则约束权力本身</strong>，'
        '目的与约束方向不同。三态表用「方向继承 / 体例演变 / 学派断绝」分列，就是为了避开这类混淆。',
    ],
    'sections': [layers_section()],
    'faq': [
        ('「外儒内法」是古人原话吗？', '这是后世对汉以后治理组合的概括性说法，'
         '本站把它作为解释框架使用，不作为某朝原典引文。'),
        ('法家和现代法治能算一回事吗？', '不能。方向上有可追的继承，'
         '法源、目的与约束机制完全不同，详见「今天落点」与三态小结。'),
    ],
    'siblings': '<a href="thread-myth.html">神话传说</a> · <a href="thread-ru.html">儒家</a> · '
                '<a href="thread-dao.html">道家·道教</a> · <a href="thread-fo.html">佛家·佛教</a> · '
                '<a href="thread-patronage.html">尊崇偏向总表</a>',
})


# ============================================================ 道家·道教
THREADS.append({
    'id': 'dao', 'no': '04', 'icon': '☯️', 'name': '道家·道教',
    'title': '老庄与道教：一套哲学和一种信仰怎样分流又合流',
    'subtitle': '思想与信仰 04 ｜ 「顺其自然」来自哲学，神仙谱系与节俗来自信仰',
    'lead': '「道家」与「道教」常被混着说，其实是<strong>两条相关但不同的线</strong>：'
            '前者是先秦以老庄为代表的哲学，讲道、自然、无为、齐物；'
            '后者是汉末以后逐渐组织化的宗教，有教团、经典、戒律、宫观与斋醮。'
            '两者在后世反复交融，又一起渗进语言、艺术、养生与节俗。'
            '这条线的答案是<strong>哲学语汇继承、宗教组织演变、神仙方术的官方地位断绝</strong>。',
    'stations': [
        ('xianqin', '老子、庄子：「道」「自然」「无为」「齐物」；与儒家、法家并列为诸子之一', '继承', 'figures.html'),
        ('qin', '方士与神仙说渐兴，求仙活动见于秦，但尚无组织化道教', '演变', 'events.html'),
        ('han', '黄老之学一度用于治国；东汉末年太平道、五斗米道等组织化道教出现', '演变', 'events.html'),
        ('sanguo', '战乱中隐逸与养生之风抬头，道教在地方传播', '演变', 'figures.html'),
        ('jin', '玄学以老庄解经，葛洪等把道教理论化，哲学与信仰开始深度交织', '演变', 'figures.html'),
        ('nanbeichao', '道教经典整理与教义体系化，与佛教论争并立', '演变', 'figures.html'),
        ('sui', '统一后宗教纳归国家管理，宫观与度牒制度渐备', '演变', 'institution.html'),
        ('tang', '朝廷追尊老子、尊道，道教地位显著提升；斋醮与节俗结合', '演变', 'events.html'),
        ('wudai', '乱世中道教延续，地方宫观与民间信仰交错', '演变', 'events.html'),
        ('song', '内丹学兴起，道教进一步哲理化；民间神祠大量被纳入', '演变', 'figures.html'),
        ('yuan', '全真道兴盛，教团组织与戒律体系发展', '演变', 'figures.html'),
        ('ming', '正一道与全真并立，符箓、斋醮深入民间日常', '演变', 'figures.html'),
        ('qing', '教团相对收缩，但神仙谱系、节俗与民间信仰深度沉淀', '继承', 'life.html'),
        ('minguo', '在「迷信」之议中受冲击，宫观与仪式部分转型', '演变', 'events.html'),
        ('xinz', '作为传统文化、哲学与民俗被整理研究，节俗与语汇仍活跃', '继承', 'life.html'),
    ],
    'patronage': [
        '历代对道家的尊崇，明显分成两层：'
        '<strong>对老庄哲学</strong>多在士人层面（魏晋玄学、宋以后内丹与义理）；'
        '<strong>对道教教团</strong>则取决于朝廷态度（唐追尊老子、宋整理道藏、元重全真、明用符箓斋醮）。'
        '同一朝可以一边谈玄理、一边管度牒，两件事不矛盾。',
        '也要看清<strong>「尊崇」的代价</strong>：被纳入祀典与度牒体系，'
        '意味着宫观、田产与人员都要受国家管理；一旦朝廷转向或财政吃紧，'
        '减度牒、并宫观常随之而来。'
        '与 <a href="thread-fo.html">佛家·佛教线</a>、'
        '<a href="thread-patronage.html">尊崇偏向总表</a> 对读最清楚。',
    ],
    'turning': [
        ('转折一：汉末从「学说」长成「教团」', [
            p('老庄原本是文本与思想，东汉末年太平道、五斗米道一类组织出现，'
              '有了信众、首领、戒律与仪式，<strong>才谈得上「道教」</strong>。'
              '见 <a href="../han/events.html">汉朝·历史大事</a>。')]),
        ('转折二：魏晋玄学把老庄接进士人话语', [
            p('玄学以老庄解经，「自然」与「名教」之辩把道家哲学变成士人日常谈资。'
              '这一步决定了<strong>「顺其自然」这类说法会长期留在汉语里</strong>，'
              '而不只留在道藏中。见 <a href="../jin/figures.html">晋朝·关键人物</a>。')]),
        ('转折三：唐以后尊崇与管制同步', [
            p('朝廷追尊老子、设崇玄学、规范度牒，'
              '既是抬举也是纳入管理。'
              '<strong>「被尊崇」与「被登记」往往同时发生</strong>，'
              '这一点在佛道两线上几乎完全对称。'
              '见 <a href="../tang/events.html">唐朝·历史大事</a>、'
              '<a href="../sui/institution.html">隋朝·国家机构</a>。')]),
    ],
    'triad': [
        ('<strong>继承</strong>', '道、自然、无为、齐物等语汇；养生、节俗、神仙谱系与民间信仰'),
        ('<strong>演变</strong>', '由诸子哲学 → 玄学义理 → 组织化教团与内丹 → 传统文化与民俗研究'),
        ('<strong>断绝</strong>', '方士求仙的官方地位、以度牒与宫观为核心的旧管理体系、被视作「迷信」而退场的若干仪式'),
    ],
    'today': [
        '饭桌上一句「顺其自然」，书画里一片留白，节庆里一套神祠与庙会的规矩，'
        '分别来自这条线的不同层：<strong>哲学、艺术、民俗</strong>。'
        '它们不是同一件东西，却共用同一批词。'
        '这正是 <a href="../xinz/life.html">新中国·百姓生活</a> 那页把「节庆背后压着信仰层」'
        '单独拎出来讲的原因。',
        '用户说「这些都塑造了今天的我们」，'
        '道家道教给出的答案偏在<strong>语言与审美</strong>：'
        '不强求、留余地、顺时序，这些取向不靠制度强制执行，靠的是几千年反复使用。',
    ],
    'sections': [layers_section()],
    'faq': [
        ('道家和道教是一回事吗？', '不是。前者指先秦以老庄为代表的哲学，'
         '后者指汉末以后组织化的宗教；本站刻意用「·」并列，就是提醒两者分流又合流。'),
        ('唐「尊道」等于独尊道教吗？', '不等于。唐代佛教同样大盛，'
         '「独尊」多为后世概括，详见 <a href="thread-patronage.html">尊崇偏向总表</a>。'),
    ],
    'siblings': '<a href="thread-myth.html">神话传说</a> · <a href="thread-ru.html">儒家</a> · '
                '<a href="thread-fa.html">法家</a> · <a href="thread-fo.html">佛家·佛教</a> · '
                '<a href="thread-patronage.html">尊崇偏向总表</a>',
})

# ============================================================ 佛家·佛教
THREADS.append({
    'id': 'fo', 'no': '05', 'icon': '🪷', 'name': '佛家·佛教',
    'title': '佛教中国化：一个外来信仰怎样进入日常汉语',
    'subtitle': '思想与信仰 05 ｜ 前两站标「—」＝尚未传入，之后 13 站看它怎么变成自己的',
    'lead': '佛教是这几条线里<strong>唯一有明确「入场点」</strong>的：'
            '先秦与秦两站在全景表里标「—」，表示尚未传入；'
            '汉以后从译经、格义、判教到宗派确立，用了几百年完成中国化。'
            '它给汉语留下的远不止宗教：<strong>世界、刹那、觉悟、因缘、缘分、菩萨心肠</strong>，'
            '今天都还在最普通的句子里。',
    'stations': [
        ('xianqin', '佛教尚未传入，本线自此站之后起（表中「—」＝尚未入场）', '—', 'foreign.html'),
        ('qin', '佛教尚未传入，同期方士与神仙说渐兴，为后来的理解方式留下背景', '—', 'events.html'),
        ('han', '佛教初传，译经开始，时人常以黄老、神仙说比附理解', '演变', 'foreign.html'),
        ('sanguo', '译经与戒律渐备，江南、交州一线有传播', '演变', 'foreign.html'),
        ('jin', '般若学与玄学交融、「格义」之学兴，僧团组织发展', '演变', 'figures.html'),
        ('nanbeichao', '佛教大盛，译经、判教与学派并起；寺产、度牒问题开始出现', '演变', 'figures.html'),
        ('sui', '统一后设僧官、规范度牒，宗教管理纳入国家制度', '演变', 'institution.html'),
        ('tang', '玄奘译经、宗派确立（天台、华严、禅、净等），中国化基本完成', '继承', 'figures.html'),
        ('wudai', '北方限制与南方护持并存，禅宗在南方延续', '演变', 'events.html'),
        ('song', '禅净并行，深入士人与民间日常；语录、灯录体裁成熟', '继承', 'figures.html'),
        ('yuan', '朝廷崇藏传佛教，汉地禅净继续', '演变', 'figures.html'),
        ('ming', '佛教与民间信仰、斋醮、善书广泛结合', '演变', 'figures.html'),
        ('qing', '藏传佛教与朝廷礼制关系密切，汉地佛教延续', '演变', 'figures.html'),
        ('minguo', '佛教革新与佛学研究兴起，庙产兴学等争议出现', '演变', 'events.html'),
        ('xinz', '作为传统文化与宗教生活被整理研究，节俗与语汇仍活跃', '继承', 'life.html'),
    ],
    'patronage': [
        '历代对佛教的取舍波动很大：<strong>南北朝与唐是大盛与定型期</strong>，'
        '隋把僧官、度牒纳入国家管理，唐有译经与宗派的高峰，'
        '也有对寺产与僧尼规模的整顿；五代南北不一，宋以后转入日常化与文本化，'
        '元明各有侧重，清与藏传佛教关系尤深。',
        '关键判断是：<strong>「尊崇」和「管制」常是同一套政策的两面</strong>。'
        '设僧官、发度牒、定寺额，既是承认其地位，也是把教团纳入可查的台账。'
        '这与 <a href="thread-dao.html">道家·道教线</a> 几乎对称，'
        '合看 <a href="thread-patronage.html">尊崇偏向总表</a> 更直观。',
    ],
    'turning': [
        ('转折一：汉晋「格义」——用本土概念理解外来经典', [
            p('初传时期常借老庄、玄学的现成词去比附佛经概念，史称格义。'
              '这一步虽然会带来误读，却让外来思想<strong>第一次能被汉语讨论</strong>。'
              '见 <a href="../han/foreign.html">汉朝·对外关系</a>、'
              '<a href="../jin/figures.html">晋朝·关键人物</a>。')]),
        ('转折二：唐代宗派确立——中国化完成', [
            p('玄奘等译经把文本基础补齐，天台、华严、禅、净等宗派各自成立，'
              '不再是「印度的佛教在中国」，而是<strong>汉语世界自己的佛教</strong>。'
              '见 <a href="../tang/figures.html">唐朝·关键人物</a>。')]),
        ('转折三：宋以后沉进日常', [
            p('语录、灯录、净土信仰、斋会与善书，让佛教从译经与义理的高处'
              '落进市井生活。<strong>「世界」「刹那」「缘分」这类词就是这样变成普通汉语的</strong>。'
              '见 <a href="../song/figures.html">宋朝·关键人物</a>、'
              '<a href="../ming/figures.html">明朝·关键人物</a>。')]),
    ],
    'triad': [
        ('<strong>继承</strong>', '世界、刹那、觉悟、因缘、缘分等日常语汇；节俗、造像艺术与寺院文化'),
        ('<strong>演变</strong>', '由译经与格义 → 判教与宗派 → 语录灯录与民间日常 → 传统文化与学术研究'),
        ('<strong>断绝</strong>', '度牒、僧官与寺额为核心的旧管理体系；以格义方式比附解经的早期做法'),
    ],
    'today': [
        '最能说明「塑造了今天的我们」的，不是寺院数量，而是<strong>汉语本身</strong>：'
        '说「一刹那」「有缘分」「大千世界」「菩萨心肠」时，'
        '没有人会意识到这是翻译带来的词，但它们已经彻底本土化。'
        '<a href="../xinz/figures.html">新中国·关键人物</a> 把这一行单列进思想索引，原因就在这里。',
        '按三态口径：佛教作为信仰与学术传统属<strong>继承</strong>，'
        '组织形态与管理制度属<strong>演变</strong>，'
        '旧度牒僧官体系属<strong>断绝</strong>。'
        '与 <a href="../xinz/life.html">新中国·百姓生活</a> 的节庆段落、'
        '<a href="../atlas/glossary.html">术语词典</a> 相关词条可互相对读。',
    ],
    'sections': [layers_section()],
    'faq': [
        ('为什么全景表前两站是「—」？', '佛教在先秦与秦尚未传入，'
         '本站用「—」标「尚未入场」，不硬套三态，避免把「没有」写成「断绝」。'),
        ('「格义」是准确的翻译方法吗？', '不是严格翻译，而是早期用本土概念比附理解的过渡方式，'
         '后来被更精确的译经与判教取代。'),
    ],
    'siblings': '<a href="thread-myth.html">神话传说</a> · <a href="thread-ru.html">儒家</a> · '
                '<a href="thread-fa.html">法家</a> · <a href="thread-dao.html">道家·道教</a> · '
                '<a href="thread-patronage.html">尊崇偏向总表</a>',
})


# ============================================================ 尊崇偏向总表（横切）
PATRONAGE = [
    ('xianqin', '诸子之一，未居官学', '老庄哲学成形', '尚未传入', '商鞅、韩非集大成', '《山海经》与古史叙事', 'figures.html'),
    ('qin', '不居官学', '方士与神仙说', '尚未传入', '以法为教，地位最尊', '「皇帝」取三皇五帝', 'institution.html'),
    ('han', '立五经博士，转官学', '黄老治国；末叶道教萌生', '初传，译经始', '学派退场，骨架留存', '谶纬祥瑞、《五帝本纪》', 'events.html'),
    ('sanguo', '经学衰微', '隐逸养生之风', '译经与戒律渐备', '刑名考课受重', '祥瑞谶语仍见', 'figures.html'),
    ('jin', '玄学以老庄解经', '道教理论化', '格义、般若与玄学交融', '刑名不居主流', '志怪小说兴起', 'figures.html'),
    ('nanbeichao', '儒释道并立论争', '经典整理、教义体系化', '大盛，译经判教并起', '律学细化', '志怪与佛教故事合流', 'figures.html'),
    ('sui', '经义与科举雏形', '宫观度牒渐备', '设僧官、规范度牒', '《开皇律》定框架', '祀典与古圣先王祭祀', 'institution.html'),
    ('tang', '《五经正义》统一经义', '追尊老子，尊道', '译经高峰、宗派确立', '《唐律疏议》集大成', '传奇文学化、神灵谱系', 'figures.html'),
    ('wudai', '文教不修', '地方宫观延续', '南北限护不一', '法度随政权反复', '地方神祠流行', 'events.html'),
    ('song', '理学兴起、四书上升', '内丹学、哲理化', '禅净并行、语录灯录', '《宋刑统》与编敕', '《太平广记》汇编保存', 'figures.html'),
    ('yuan', '程朱定为科试内容', '全真道兴盛', '崇藏传佛教', '律令与习惯法并存', '戏曲话本取神话题材', 'figures.html'),
    ('ming', '八股取士、朱注定本', '正一与全真并立', '与民间信仰、善书结合', '《大明律》与《大诰》', '神魔小说定型', 'figures.html'),
    ('qing', '理学为官学、考据大兴', '教团收缩、民俗沉淀', '藏传佛教与礼制相关', '律例合编定型后退出', '古史辨伪与庙会延续', 'figures.html'),
    ('minguo', '读经退学制，转学术', '受「迷信」之议冲击', '佛教革新与佛学研究', '近代法典体系接续', '古史辨请出信史', 'events.html'),
    ('xinz', '传统文化与日用伦理', '哲学与民俗被整理研究', '传统文化与宗教生活', '法典与部门法体系', '文化遗产与节俗符号', 'figures.html'),
]


def render_patronage():
    rows = []
    for period, ru, dao, fo, fa, myth, topic in PATRONAGE:
        href = '../%s/%s' % (period, topic)
        assert os.path.isfile(os.path.join(ROOT, period, topic)), href
        rows.append((PERIOD_NAMES[period], ru, dao, fo, fa, myth,
                     '<a href="%s">%s →</a>' % (href, PERIOD_NAMES[period])))
    big = table(['时期', '儒家', '道家·道教', '佛家·佛教', '法家 / 秦制', '神话与祀典', '回链'], rows)
    entries = ('<a href="thread-myth.html">🐉 神话传说</a> · <a href="thread-ru.html">📜 儒家</a> · '
               '<a href="thread-fa.html">⚖️ 法家</a> · <a href="thread-dao.html">☯️ 道家·道教</a> · '
               '<a href="thread-fo.html">🪷 佛家·佛教</a>')
    body = '\n'.join([
        sec('📌 先给结论', [box('definition-box', '📝 一句话总结',
            '「独尊某一家」多半是<strong>后世对某一朝的概括</strong>，不是历朝实况。'
            '同一时期常常同时尊好几家：唐尊道而佛教亦盛，元崇藏传佛教却以程朱取士，'
            '汉以后「外儒内法」的价值话语与运行骨架也不出自同一家。'
            '所以本表按<strong>时期 × 五条线</strong>横切，每格只记该朝最可核验的偏向，'
            '不把复杂状态压成一个词。')]),
        sec('🗺️ 全景表：15 时期 × 5 条线', [big]),
        sec('🔎 怎么读这张表', [
            p('<strong>横着看</strong>：同一朝对五条线的取舍，能看出「尊崇」从来不是单选项。'
              '<strong>竖着看</strong>：某一条线在哪几朝被抬举、在哪几朝被管制，'
              '正好对应各线全景表里的继承 / 演变 / 断绝。'),
            p('每格尽量只写<strong>制度文本或通行史实可核验</strong>的部分：'
              '立博士、设僧官、定科试范围、修律、汇编类书这类动作，'
              '都有明确落点；至于「某帝 personally 信什么」一类难以核验的说法，本表不收。'),
            box('warning-box', '⚠️ 「尊崇」和「管制」常是同一套政策',
                '设僧官、发度牒、定寺额、立五经博士、以朱注八股取士——'
                '既是承认地位，也是把教团或学说纳入可查、可管的国家台账。'
                '读表时不要把「被尊崇」自动理解成「不受约束」。')]),
        sec('👑 三个判断', [
            p('<strong>一，官学地位是最容易变的东西。</strong>儒在秦不居官学、在汉立博士、'
              '在清末失去制度依托；道在唐被追尊、在近代受「迷信」之议冲击；'
              '佛在南北朝与唐大盛，也在若干时期被整顿寺产。'),
            p('<strong>二，管理框架比偏好更持久。</strong>度牒、僧官、科试范围、律令编纂这类'
              '「怎么管」的安排，往往比「尊哪一家」延续得更久，也更值得追。'),
            p('<strong>三，退出制度不等于消失。</strong>科举、读经、律例合编、'
              '把神话当信史，都在近代整体退场；'
              '但语汇、节俗、审美与伦理留了下来，'
              '这正是 <a href="../xinz/index.html">新中国·以史通今</a> 三态表里'
              '「断绝」与「继承」可以同时成立的原因。')]),
        sec('🧭 五条线的入口', [p(entries),
            p('每条线都有 15 站全景表、历代尊崇偏向、三个转折、三态小结与今天落点，'
              '并逐站回链对应时期页。入口只此一处，不再另造第二套导航。')]),
        layers_section(),
    ])
    faq = sec('❓ 常见误解，一次说清', [
        box('warning-box', '「罢黜百家，独尊儒术」是汉代原话吗？',
            '这一概括与汉代实际政策之间，学界长期有讨论；本表只记「立五经博士」等可核验动作，'
            '不把后世概括当成原典。'),
        box('warning-box', '唐「尊道」是不是就排斥佛教？',
            '不是。唐代恰是佛教译经与宗派确立的高峰。'
            '把「尊崇偏向」读成「非此即彼的排他」会严重失真，'
            '所以本表坚持五行并列。')])
    html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, maximum-scale=5.0, user-scalable=yes">
<title>历朝对教派与思想的尊崇偏向总表 - 全史通·思想与信仰 06 | 飞飞的知识库</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=Noto+Sans+SC:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../common.css">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<div class="progress-bar" id="progressBar"></div>
%s
<div class="container">
    <div class="header">
        <div class="breadcrumb">
            <a href="../index.html">网站首页</a> &gt; <a href="../quanshitong.html">全史通</a> &gt; <a href="index.html">纵贯线索</a> &gt; 思想与信仰 06 尊崇偏向总表
        </div>
        <h1>👑 历朝对教派与思想的尊崇偏向总表</h1>
        <p style="color: var(--text-gray); font-style: italic;">思想与信仰 06 ｜ 15 个时期 × 5 条线，一张表看清「谁被抬举、谁被管制」</p>
        <div style="margin-top:10px;color:var(--text-gray);font-size:0.9em;">🕰️ 与 5 条纵贯线互为横切视图　｜　每格只记制度文本或通行史实可核验的部分</div>
    </div>
%s
%s
    <div class="section">
        <h2>🔗 接着读</h2>
        <div class="definition-box">
            <h4>回到三层结构</h4>
            <p><a href="index.html">→ 纵贯线索总览</a>　·　<a href="tax-line.html">→ 赋税两千年 01</a>　·　<a href="glossary.html">→ 术语词典</a>　·　<a href="../quanshitong.html">→ 全史通门户</a>　·　<a href="../index.html">→ 知识库首页</a></p>
        </div>
    </div>
    <footer style="text-align:center;padding:30px 0;color:var(--text-gray);font-size:0.85em;">
        飞飞的知识库 · 全史通　｜　偏向只是横切视图，完整因果链请看各条纵贯线
    </footer>
</div>
<script src="../common.js"></script>
</body>
</html>''' % (nav(None), body, faq)
    return resolve_thread_links(html)


def build():
    os.makedirs(OUT, exist_ok=True)
    # 两轮：第一轮产出文件，第二轮让「线 ↔ 总表」互相链接全部生效（幂等、成本极低）
    for _ in (0, 1):
        pages = [('thread-%s.html' % t['id'], render(t)) for t in THREADS]
        pages.append(('thread-patronage.html', render_patronage()))
        for fn, page in pages:
            with open(os.path.join(OUT, fn), 'w', encoding='utf-8', newline='\n') as f:
                f.write(page)
    total = sum(len(pg) for _, pg in pages)
    for t in THREADS:
        print('  thread-%-18s %6d B  %d 站' % (t['id'] + '.html',
              len(render(t)), len(t['stations'])))
    print('  thread-patronage.html  %6d B  15 时期 × 5 线' % len(render_patronage()))
    print('>> atlas: %d 条思想与信仰线 + 1 张总表 / 合计 %s B'
          % (len(THREADS), format(total, ',')))


if __name__ == '__main__':
    build()
