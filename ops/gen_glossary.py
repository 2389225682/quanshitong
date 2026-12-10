# -*- coding: utf-8 -*-
"""
全史通术语词典生成器 —— 按朝代分卷
=====================================
数据源：各时期 tax / military / institution / law 页中真实出现的制度术语，
        以及 song/jingkang.html 的概念专章。不新编史实。
用法：  python ops/gen_glossary.py
输出：  atlas/glossary.html（总索引）
        atlas/glossary-<卷id>.html（仅当该卷词条数达到 SPLIT_THRESHOLD 时自动生成）

容量规则：单卷 ≥ 40 条即自动拆成独立子页。总页保留卷首入口与原 id 锚点，
          从别处点「某某卷」不会失效；词条里的「参见 #vol-xxx」、分卷导航、
          层级交叉视图的词条链接，全部由生成器按「该卷是否已拆」统一改写。

新增词条只改下面 VOLUMES 里的 rows 并重跑，不手改 HTML。
触发测试：build(volumes=副本, threshold=...) 可把产物写到临时目录验证，不污染仓库。
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'atlas', 'glossary.html')

LEVEL = {
    'A': ('🟢', 'A 正史'),
    'B': ('🟡', 'B 存疑 / 伪书'),
    'C': ('🟠', 'C 小说话本'),
    'D': ('🔵', 'D 后世记忆 / 学术新解'),
    'S': ('🧭', '全站结构'),
}


def R(term, definition, cite, level, href, label):
    """一条词条：名称 / 一句话定义 / 出处 / 史料层级 / 回链 / 回链文字"""
    return (term, definition, cite, level, href, label)


# ---------- 容量规则：单卷达到阈值自动拆独立子页 ----------
SPLIT_THRESHOLD = 40          # 达到 40 条（含）即拆；用户 2026-12-09 定的规则
GLOSSARY_MAIN = 'glossary.html'


def vol_count(v):
    """该卷词条总数"""
    return sum(len(rows) for _, rows in v['tables'])


def split_ids(volumes, threshold=SPLIT_THRESHOLD):
    return {v['id'] for v in volumes if vol_count(v) >= threshold}


def vol_href(vid, split):
    """指向某一卷：拆了去子页，没拆留在总页锚点"""
    return ('glossary-%s.html' % vid) if vid in split else ('#vol-%s' % vid)


def term_href(vid, tid, split):
    """指向某一条词条：拆了去子页对应 tr，没拆留总页锚点"""
    return ('glossary-%s.html#%s' % (vid, tid)) if vid in split else ('#%s' % tid)


def rewrite_vol_links(html, split, current=None, in_subpage=False):
    """把词条定义里手写的 href="#vol-xxx" 改写为规范链接。
    current=当前页所属卷 id；in_subpage=True 时，指向其他卷一律跨页到总页或对应子页
    （因为子页里根本没有别的卷的 #vol-xxx 锚点，直接留页内锚点会变坏链）。"""
    def rep(m):
        vid = m.group(1)
        if vid == current:
            return 'href="#vol-%s"' % vid
        if in_subpage:
            return 'href="%s"' % (('glossary-%s.html' % vid) if vid in split
                                  else ('glossary.html#vol-%s' % vid))
        return 'href="%s"' % vol_href(vid, split)
    return re.sub(r'href="#vol-([a-z0-9_-]+)"', rep, html)


def render_tables(v, split, in_subpage=False):
    """渲染一卷的全部词条表，总页与子页共用，保证 tr id 与链接口径一致。"""
    out = []
    for ti, (title, rows) in enumerate(v['tables']):
        out.append('        <h3 id="tbl-%d">%s</h3>\n' % (ti + 1, title))
        out.append('        <div class="comparison-table">\n        <table>\n')
        out.append('        <thead><tr><th>词条</th><th>一句话定义</th><th>出处 / 层级</th><th>展开</th></tr></thead>\n        <tbody>\n')
        for ri, (term, definition, cite, lv, href, label) in enumerate(rows, 1):
            tid = 't-%s-%d-%d' % (v['id'], ti + 1, ri)
            definition = rewrite_vol_links(definition, split, current=v['id'], in_subpage=in_subpage)
            out.append('        <tr id="%s"><td><strong>%s</strong><br><span style="font-size:0.8em;">%s</span></td>'
                       '<td>%s</td><td>%s</td><td><a href="%s">%s</a></td></tr>\n'
                       % (tid, term, level_badge(lv), definition, cite, esc_link(href), label))
        out.append('        </tbody></table>\n        </div>\n')
    return ''.join(out)


VOLUMES = [
    dict(id='xianqin', num='01', name='先秦', era='夏商周 · 春秋战国',
         note='全史通的时间轴起点。多数学说来自后世追记，凡有争议一律标层级。',
         tables=[('制度与法制', [
             R('井田制', '西周土地制度：方里划井字为九区，中一区为公田、八夫助耕，收获归领主，土地不得买卖。学界对其是否普遍实行仍有争议。',
               '《孟子》《周礼》系统；实行程度存疑', 'B', '../xianqin/tax.html', '先秦 · 税收'),
             R('初税亩', '春秋鲁国「不分公田私田，按亩征税」，实际承认土地私有，被视为古代赋税第一次重大改革。',
               '《左传》系统记载', 'A', '../xianqin/tax.html', '先秦 · 税收'),
             R('分封制 / 宗法制', '以血缘分封诸侯、嫡长子继承，构成「家国同构」的政治骨架；秦以后被郡县制取代。',
               '《史记》《左传》及金文', 'A', '../xianqin/institution.html', '先秦 · 机构'),
             R('铸刑书', '前 536 年郑国子产把刑法铸于鼎上公布，打破「刑不可知则威不可测」，是成文法公布之始。',
               '《左传·昭公六年》原文见站内页', 'A', '../xianqin/law.html', '先秦 · 法律'),
         ])]),
    dict(id='qin', num='02', name='秦', era='前 221 — 前 207',
         note='第一个中央集权郡县制王朝，制度密度高、存续极短。',
         tables=[('制度与法制', [
             R('什伍连坐', '民户五家为伍、十家为什编组，一家犯罪不告发则同伍同什连带受罚，是秦律「轻罪重罚」的基层抓手。',
               '睡虎地秦简、《史记·商君列传》', 'A', '../qin/law.html', '秦 · 法律'),
             R('口赋 / 刍藁', '除按地收田租外，按户计口征人头税「口赋」，另征草料税「刍藁」，睡虎地秦简有具体标准。',
               '睡虎地秦简《田律》', 'A', '../qin/tax.html', '秦 · 税收'),
             R('郡县制', '废分封、行郡县，郡守县令由中央任免；前 221 年廷议之争后定型，为后世两千余年地方行政骨架。',
               '《史记·秦始皇本纪》', 'A', '../qin/institution.html', '秦 · 机构'),
             R('虎符', '调兵信物，剖为两半、右半在君左半在将，合符方能发兵；信陵君窃符救赵即其著名用例。',
               '《史记》及秦虎符实物', 'A', '../qin/military.html', '秦 · 军政'),
         ])]),
    dict(id='han', num='03', name='汉', era='前 202 — 220',
         note='承秦制而反之：田租轻、人头税重，法律由苛入宽。',
         tables=[('制度与法制', [
             R('算赋 / 口赋', '汉代人头税：成人纳算赋、儿童纳口赋，与田租、徭役、兵役并列为农民四大负担。',
               '《汉书·食货志》系统', 'A', '../han/tax.html', '汉 · 税收'),
             R('田租十五税一 / 三十税一', '汉高祖行十五税一，文帝时减为三十税一，东汉光武帝复三十税一；田租轻而人头税重是汉代赋役特点。',
               '《汉书·食货志》', 'A', '../han/tax.html', '汉 · 税收'),
             R('约法三章', '前 206 年刘邦入关中「杀人者死，伤人及盗抵罪」，尽废秦苛法，是汉初休养生息的政治起点。',
               '《史记·高祖本纪》', 'A', '../han/law.html', '汉 · 法律'),
             R('《九章律》', '萧何摭取秦律、增户兴厩三篇成九章，为汉律主体；站内页有「原文 + 白话」对照。',
               '《汉书·刑法志》', 'A', '../han/law.html', '汉 · 法律'),
             R('南北军', '京师禁军分南军（卫尉统、守宫城）与北军（中尉统、守京城），是中央直属兵力的核心。',
               '《汉书·百官公卿表》', 'A', '../han/military.html', '汉 · 军政'),
         ])]),
    dict(id='sanguo', num='04', name='三国', era='220 — 280',
         note='乱世里的制度实验：军粮、兵源、选官都被重新设计。',
         tables=[('制度与法制', [
             R('屯田制', '曹操募民或兵垦荒，分民屯与军屯，用官牛者官六民四，解决乱世军粮；站内页详列运作与成效。',
               '《三国志·魏书》', 'A', '../sanguo/tax.html', '三国 · 税收'),
             R('世兵制（士家 / 军户）', '兵户世代为兵、另立军籍不属郡县，社会地位低下，须放免方得平民身分。',
               '《三国志》及历代兵制史料', 'A', '../sanguo/military.html', '三国 · 军政'),
             R('九品中正制', '曹魏陈群所立，由中正按家世与行状评品第授官，成为魏晋南北朝主要选官制度。',
               '《三国志·魏书·陈群传》', 'A', '../sanguo/institution.html', '三国 · 机构'),
             R('八议', '《魏律》把议亲、议故等八类特权人物纳入减刑议罪范围，是法律儒家化的标志性条款。',
               '《魏律》《晋律》相承', 'A', '../sanguo/law.html', '三国 · 法律'),
         ])]),
    dict(id='jin', num='05', name='晋', era='265 — 420',
         note='门阀与皇权共治，法律儒家化加深，田制试图给占田设上限。',
         tables=[('制度与法制', [
             R('占田制', '西晋按丁男丁女规定占田与课田亩数，试图在世家大族兼并之后重新划定小农份地。',
               '《晋书·食货志》', 'A', '../jin/tax.html', '晋 · 税收'),
             R('品官占田荫客制', '按官品高低限定可占田顷数与可荫庇佃客、衣食客户数，是门阀特权的法定化。',
               '《晋书·食货志》', 'A', '../jin/tax.html', '晋 · 税收'),
             R('《晋律》与张斐、杜预注', '泰始律文简约、儒家化加深，张斐杜预作注使律学成为专门学问，为南北朝律典范本。',
               '《晋书·刑法志》', 'A', '../jin/law.html', '晋 · 法律'),
             R('门阀政治「王与马，共天下」', '东晋皇权与士族共治，门下省崛起、三省雏形形成，相权结构因此改变。',
               '《晋书·王敦传》', 'A', '../jin/institution.html', '晋 · 机构'),
         ])]),
    dict(id='nanbeichao', num='06', name='南北朝', era='420 — 589',
         note='北朝制度输出最强的一段：均田、府兵、律典都从这里长出来。',
         tables=[('制度与法制', [
             R('均田制', '北魏按丁口授露田、桑田，露田身死还官、桑田可传子孙，是隋唐田制的直接源头。',
               '《魏书·食货志》', 'A', '../nanbeichao/tax.html', '南北朝 · 税收'),
             R('露田 / 桑田', '均田制下的两类授田：露田种谷物、须还授；桑田种桑榆、可作世业。',
               '《魏书·食货志》', 'A', '../nanbeichao/tax.html', '南北朝 · 税收'),
             R('府兵制（创立）', '西魏宇文泰大统年间整合豪强部曲，设六柱国、二十四军，府兵与民籍分开；北周承之，隋唐再改造。参见 <a href="#vol-sui">隋卷</a>、<a href="#vol-tang">唐卷</a>。',
               '《后魏书》《周书》；创于西魏北周', 'A', '../nanbeichao/military.html', '南北朝 · 军政'),
             R('重罪十条', '《北齐律》把十类最重罪名单列、不得议减，后演为隋唐「十恶」。',
               '《隋书·刑法志》', 'A', '../nanbeichao/law.html', '南北朝 · 法律'),
         ])]),
    dict(id='sui', num='07', name='隋', era='581 — 618',
         note='整合魏晋南北朝三百年制度实验，定型为三省六部与《开皇律》。',
         tables=[('制度与法制', [
             R('三省六部制（确立）', '隋文帝整合魏晋以来尚书、中书、门下三省，尚书省下分六部；唐再完善为「中书出令、门下封驳、尚书执行」。参见 <a href="#vol-tang">唐卷</a>。',
               '人民网《中国古代行政级别》；确立于隋、完善于唐', 'A', '../sui/institution.html', '隋 · 机构'),
             R('《开皇律》', '隋文帝删繁就简，定十二篇、五刑，废前代酷刑，为《唐律疏议》直接蓝本。',
               '《隋书·刑法志》', 'A', '../sui/law.html', '隋 · 法律'),
             R('府兵制（改造）', '隋改骠骑府、后为鹰扬府，军士编入户籍、从事生产，兵农合一、中央集权在军制上加强。',
               '《隋书》兵志系统', 'A', '../sui/military.html', '隋 · 军政'),
             R('均田制（承袭）', '沿用北朝均田、按丁授田，是租庸调成立的前提。参见 <a href="#vol-nanbeichao">南北朝卷</a>、<a href="#vol-tang">唐卷</a>。',
               '《隋书·食货志》', 'A', '../sui/tax.html', '隋 · 税收'),
         ])]),
    dict(id='tang', num='08', name='唐', era='618 — 907',
         note='租庸调与两税法的分水岭，也是中华法系成典的朝代。',
         tables=[('制度与法制', [
             R('租庸调', '每丁年纳粟二石为租、绢二丈绵三两为调、服役二十日（可纳绢代役）为庸；隋开皇二年初行，唐武德七年定制，以均田为前提。',
               '两《唐书·食货志》；隋已初行、唐前期定型', 'A', '../tang/tax.html', '唐 · 税收'),
             R('两税法', '建中元年（780）杨炎建议：按资产与土地定税，夏秋两次征收，「户无主客，以见居为簿；人无丁中，以贫富为差」。五代、宋沿袭，参见 <a href="#vol-wudai">五代卷</a>、<a href="#vol-song">宋卷</a>。',
               '《旧唐书·杨炎传》；纵贯线索另有全线梳理', 'A', 'tax-line.html', '线索 01 · 赋税两千年'),
             R('《唐律疏议》', '律文与「疏议」合编，十二篇、五刑、十恶，是中华法系现存最完整的成文法典。',
               '现存《唐律疏议》', 'A', '../tang/law.html', '唐 · 法律'),
             R('封驳', '门下省审核诏令、认为不当可驳还重拟，是三省分权中「审议」一环的关键。',
               '《唐六典》《贞观政要》', 'A', '../tang/institution.html', '唐 · 机构'),
             R('府兵制（鼎盛与瓦解）', '唐初六百三十四折冲府，「兵散于府，将归于朝」；均田瓦解后府兵逃亡殆尽，转行募兵。参见 <a href="#vol-nanbeichao">南北朝卷</a>。',
               '《新唐书·兵志》', 'A', '../tang/military.html', '唐 · 军政'),
         ])]),
    dict(id='wudai', num='09', name='五代', era='907 — 960',
         note='武人当政，制度名义承唐、实权在禁军。',
         tables=[('制度与法制', [
             R('两税法（承袭）', '唐末五代田税仍以夏秋两征为正税，另有身丁税、盐税等附加。参见 <a href="#vol-tang">唐卷</a> 两税法。',
               '《旧五代史》食货系统', 'A', '../wudai/tax.html', '五代 · 税收'),
             R('禁军与后周改革', '柴荣整编禁军、选精壮入殿前司，把地方精兵收归中央，为宋禁军体制前身。',
               '《旧五代史》《资治通鉴》', 'A', '../wudai/military.html', '五代 · 军政'),
             R('《大周刑统》', '后周以唐律为底编成「刑统」，是《宋刑统》的直接依据。参见 <a href="#vol-song">宋卷</a>。',
               '《旧五代史·刑法志》', 'A', '../wudai/law.html', '五代 · 法律'),
         ])]),
    dict(id='song', num='10', name='宋', era='960 — 1279',
         note='本卷最厚：制度术语 + 靖康专题概念专章。读者最常问的两条都在下面第二个表。',
         tables=[('制度与法制', [
             R('两税 / 身丁税', '宋承唐两税法为正税，另存身丁钱米及繁多杂税，站内页有「役外加役」的具体负担。',
               '《宋史·食货志》', 'A', '../song/tax.html', '宋 · 税收'),
             R('三衙与更戍法', '禁军由殿前司、侍卫马军司、步军司分统，统兵权与调兵权分离；更戍法使「兵不识将、将不专兵」。',
               '《宋史·兵志》', 'A', '../song/military.html', '宋 · 军政'),
             R('二府三司', '中书门下与枢密院分掌政、军，三司使掌财政，相权被一分为三。',
               '《宋史·职官志》；人民日报客户端制度举要', 'A', '../song/institution.html', '宋 · 机构'),
             R('《宋刑统》与凌迟入律', '宋承《大周刑统》并首次刊版印行，凌迟在此期入律；站内页有五刑与从刑结构。',
               '《宋史·刑法志》', 'A', '../song/law.html', '宋 · 法律'),
         ]), ('靖康专题概念专章（第 01 期）', [
             R('牵羊礼', '常误写「牵羊法」。战败之君肉袒牵羊、交付处置权的投降礼；「披羊裘、絷毡条」的靖康版本极可能是清末人把典故字面化后编造。',
               '🟢 古礼见《左传》《史记》；🟡 靖康细节出《靖康稗史·呻吟语》，杨君 2023 证伪', 'B', '../song/jingkang.html#concept-qianyang', '概念详解一'),
             R('肉袒牵羊', '脱上衣、牵羊（自比祭品）、把茅（纳贡）、面缚、衔璧、舆榇，源于古丧礼的整套亡国之礼。',
               '《史记·宋微子世家》《左传·宣公十二年》', 'A', '../song/jingkang.html#concept-qianyang', 'A.1 节'),
             R('昏德公 / 重昏侯', '金太宗给徽宗、钦宗的侮辱性封号；这才是正史里留档案的羞辱。',
               '《金史·太宗纪》《宋史》', 'A', '../song/jingkang.html#concept-qianyang', 'A.2 节'),
             R('六甲法 / 遁甲', '召请六甲神将、隐形神兵的道教方术；郭京用它令守军尽下、大开宣化门，直接导致开封城破。',
               '《宋史·钦宗本纪》《宋史·孙傅传》《三朝北盟会编》', 'A', '../song/jingkang.html#concept-liujia', '概念详解二'),
             R('六丁六甲', '甲子 / 甲戌 / 甲申 / 甲午 / 甲辰 / 甲寅六阳神与六丁六阴神，共十二位道教护法神将。',
               '《宋史·律历志》《后汉书》及道经', 'A', '../song/jingkang.html#concept-liujia', 'B.1 节'),
             R('《靖康稗史》', '号称南宋确庵 / 耐庵编的「稗史七种」，1892 年由谢家福首次拿出；沿袭 1879 年袁祖安本《会编》独有错字，近年多判为清末伪书。',
               '崔文印 1988 笺证推为信史 / 杨君 2023 证伪，两派并列', 'B', '../song/jingkang.html#sec-6', '史料辨析'),
             R('大索金帛', '城破后金人下令全城搜刮金银、熔铜器佛像、籍没权贵家产，仍不足数。',
               '《宋史·钦宗本纪》「甲子，大索金帛」', 'A', '../song/jingkang.html#sec-4', '第四节'),
             R('海上之盟', '1120 年宋金约定夹攻辽国；宋军攻燕京失利，让金人看清「富而不强」。',
               '《三朝北盟会编》《宋史》', 'A', '../song/jingkang.html#sec-1', '第一节'),
         ])]),
    dict(id='yuan', num='11', name='元', era='1271 — 1368',
         note='草原传统与中原制度并行，南北异制、蒙汉异法。',
         tables=[('制度与法制', [
             R('千户制', '蒙古军政合一的十进制编制（十户、百户、千户、万户），千户那颜领兵并治民。',
               '《元朝秘史》《元史·兵志》', 'A', '../yuan/military.html', '元 · 军政'),
             R('怯薛军', '大汗嫡系宿卫，兼护卫、家事与近侍，成员多出自贵族子弟，是元代仕进的重要途径。',
               '《元史·兵志》', 'A', '../yuan/military.html', '元 · 军政'),
             R('科差（丝料 / 包银）', '税粮之外按户等征丝与银，与「税粮」并行；元朝赋役南北异制，北方丁税地税、南方夏税秋粮。',
               '《元史·食货志》', 'A', '../yuan/tax.html', '元 · 税收'),
             R('《大札撒》与同罪异罚', '蒙古习惯法汇编；元代司法存在蒙汉有别的「同罪异罚」，站内页有原文 + 白话对照。',
               '《元史·刑法志》', 'A', '../yuan/law.html', '元 · 法律'),
         ])]),
    dict(id='ming', num='12', name='明', era='1368 — 1644',
         note='册籍治国：鱼鳞图册管地、黄册管人，赋役最终折银合并。',
         tables=[('制度与法制', [
             R('鱼鳞图册', '逐田丈量绘图编号、记业主与四至，作为田赋依据，因图状如鱼鳞得名。',
               '《明史·食货志》', 'A', '../ming/tax.html', '明 · 税收'),
             R('黄册制度', '按户登载丁口、田宅、赋役，十年一造；与鱼鳞图册「一管地、一管人」相配。',
               '《明史·食货志》', 'A', '../ming/tax.html', '明 · 税收'),
             R('一条鞭法', '嘉靖十年（1530）试行、万历九年（1581）张居正推广全国：田赋、徭役、杂税并为一条，折银按人丁与田亩分担。',
               '《明史·食货志》；纵贯线索另有全线梳理', 'A', 'tax-line.html', '线索 01 · 赋税两千年'),
             R('卫所制', '5600 人为一卫、1120 人为千户所、112 人为百户所；军籍世袭、屯田自养，五军都督府统兵而兵部调兵。',
               '《明史·兵志》；人民日报客户端兵制梳理', 'A', '../ming/military.html', '明 · 军政'),
             R('内阁（废丞相后）', '明太祖废丞相、六部直属皇帝；永乐设内阁为咨政机构，后演为行政中枢，首辅权重。',
               '《明史·职官志》；人民网制度举要', 'A', '../ming/institution.html', '明 · 机构'),
         ])]),
    dict(id='qing', num='13', name='清', era='1644 — 1912',
         note='人头税在此终结，皇权直属机构也在此走到顶点。',
         tables=[('制度与法制', [
             R('摊丁入亩 / 地丁银', '康熙五十一年（1712）「滋生人丁永不加赋」固定丁银总额；雍正元年（1723）起把丁银摊入田亩、按地征税，延续两千年的人头税由此废止。',
               '《清史稿·食货志》；站内页有分省推行时间线', 'A', '../qing/tax.html', '清 · 税收'),
             R('八旗', '努尔哈赤 1615 年编满、蒙、汉为八旗，军政合一、平时为民战时为兵；入关后另募汉人建绿营。',
               '《清史稿·兵志》', 'A', '../qing/military.html', '清 · 军政'),
             R('军机处', '雍正七年（1729）因用兵西北设军机房，后总揽军政、完全直属皇帝，形式上始终为临时机构。',
               '《清史稿·职官志》', 'A', '../qing/institution.html', '清 · 机构'),
             R('密折制度', '官员以密封折子直达御前、皇帝朱批返回，绕过常规题奏渠道，是皇权直达地方的信息通道。',
               '《清史稿》及现存朱批奏折', 'A', '../qing/institution.html', '清 · 机构'),
         ])]),
    dict(id='minguo', num='14', name='民国', era='1912 — 1949',
         note='从帝制到共和：税权、军制、宪法性文件全部重造。',
         tables=[('制度与法制', [
             R('关税自主', '晚清协定关税使税率受不平等条约约束；南京国民政府时期逐步收回关税自主权，站内页有艰难历程与成果。',
               '民国财政史；站内页有过程梳理', 'A', '../minguo/tax.html', '民国 · 税收'),
             R('盐税', '民国大宗财源之一，曾作外债担保、由盐务稽核机构征解。',
               '民国财政史', 'A', '../minguo/tax.html', '民国 · 税收'),
             R('北洋六镇', '清末新军编成六镇（师），镇—协—标—营—队—排—棚，是北洋军的编制骨干。',
               '新军营制章程；站内页有编制表', 'A', '../minguo/military.html', '民国 · 军政'),
             R('《中华民国临时约法》', '1912 年 3 月公布，改总统制为责任内阁制，是民国第一部宪法性文件。',
               '约法原文；站内页有主要内容', 'A', '../minguo/institution.html', '民国 · 机构'),
             R('六法全书', '宪法、民法、刑法、民事诉讼法、刑事诉讼法与行政法（或商法）构成的成文法体系，是清末修律以来的立法成果。',
               '民国立法史；站内页有分科说明', 'A', '../minguo/law.html', '民国 · 法律'),
         ])]),
    dict(id='common', num='附', name='跨卷通用', era='不属于任何一朝',
         note='全站结构术语：描述「知识库怎么组织」，不是史料，因此单列一卷，不硬塞进朝代。',
         tables=[('全站结构', [
             R('时期矩阵', '全史通的基础层：每个历史时期 × 11 个主题维度（机构 / 军政 / 税收 / 法律 / 生活 / 阶级 / 对外 / 物价 / 大事 / 人物 / 穿越），另有时期首页。',
               '全站结构', 'S', '../quanshitong.html#dynasties', '门户 · 探索朝代'),
             R('纵贯线索', '把 15 个时期的同一条制度线穿成一篇通史，每站回链对应朝代页——解决「15 座孤岛」问题。',
               '全站结构', 'S', 'tax-line.html', '线索 01 · 赋税两千年'),
             R('重大事件深度专题', '单点钻透层：时间线拉直 / 人物决策摊开 / 史料层级标清，每期一个独立长页。',
               '全站结构', 'S', 'deep-topics.html', '专题索引'),
             R('史料四层', '🟢 A 正史 / 🟡 B 存疑或伪书 / 🟠 C 小说话本 / 🔵 D 后世记忆与学术新解。写进公开站点的内容必须先分层。',
               '全站结构（方法论）', 'S', '../song/jingkang.html#sec-6', '靖康专题第六节'),
             R('100 倍扩充', '把「157 页 → 约 1.57 万页、8338 万字」拆成可复制的工程：生成器 + 统一模板 + 一键验收，而不是逐页注水。',
               '全站结构（工程）', 'S', 'roadmap.html', '扩充路线图'),
         ])]),
]

# 层级交叉索引里的补充项：不是词条，但最容易被误信的说法，收录以示范 C 级
LEVEL_EXTRA = {
    'C': [('徽宗被焚尸做灯油、钦宗打马球被踩死', '出《南烬纪闻》《大宋宣和遗事》等话本，C 级，正史只记二帝病卒', '../song/jingkang.html#sec-6'),
          ('《大宋宣和遗事》的靖康叙事', '宋元话本，属文学演绎而非史料', '../song/jingkang.html#sec-6')],
    'D': [('《满江红》「靖康耻，犹未雪」', '作者归属学界长期争议（余嘉锡 / 夏承焘质疑），属集体记忆符号', '../song/jingkang.html#sec-6'),
          ('杨君 2023 对《靖康稗史》的证伪', '当代学术新解，与崔文印 1988 旧说并列', '../song/jingkang.html#sec-6')],
}


def esc_link(h):
    return h


def level_badge(lv):
    e, name = LEVEL[lv]
    return '%s %s' % (e, name)


def build(volumes=None, threshold=SPLIT_THRESHOLD):
    """返回 {文件名: html}。volumes / threshold 仅供临时目录触发测试使用。"""
    V = VOLUMES if volumes is None else volumes
    split = split_ids(V, threshold)
    total = sum(vol_count(v) for v in V)
    nav_links = []
    for v in V:
        mark = ' 📦' if v['id'] in split else ''
        nav_links.append('<a href="%s">%s %s%s</a>' % (
            vol_href(v['id'], split),
            ('卷' + v['num']) if v['num'].isdigit() else '附卷', v['name'], mark))
    nav_links.append('<a href="#level-index">⚖️ 按史料层级查</a>')
    if split:
        cap_note = '其中 <strong>%d 卷</strong>已达 %d 条、已自动拆为独立子页' % (len(split), threshold)
    else:
        cap_note = '全部 %d 卷仍在总页内 · 单卷达 %d 条自动拆页' % (len(V), threshold)

    files = {}
    parts = []
    parts.append('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, maximum-scale=5.0, user-scalable=yes">
<title>全史通术语词典 · 按朝代分卷 - 全史通 | 飞飞的知识库</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=Noto+Sans+SC:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../common.css">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<div class="progress-bar" id="progressBar"></div>
<nav class="nav">
    <a href="index.html" class="logo">🧵 全史通 · 导航层</a>
    <button class="nav-toggle" aria-label="菜单">☰</button>
    <div>
        <a href="../quanshitong.html">全史通门户</a>
        <a href="index.html">线索总览</a>
        <a href="tax-line.html">赋税两千年</a>
        <a href="deep-topics.html">深度专题</a>
        <a href="glossary.html" class="active">术语词典</a>
        <a href="roadmap.html">扩充路线图</a>
    </div>
</nav>
<div class="container">
    <div class="header">
        <div class="breadcrumb">
            <a href="../index.html">网站首页</a> &gt; <a href="../quanshitong.html">全史通</a> &gt; <a href="index.html">纵贯线索</a> &gt; 术语词典
        </div>
        <h1>📖 全史通术语词典 · 按朝代分卷</h1>
        <p style="color: var(--text-gray); font-style: italic;">规模变大之后，最怕「同一个词在这页是这个意思、那页是那个意思」。这一页把跨页反复出现的概念收成一处：定义、出处、史料层级、去哪看全文。</p>
        <div style="margin-top:10px;color:var(--text-gray);font-size:0.9em;">当前收录 <strong>%d 条</strong> · 14 个朝代卷 + 1 个跨卷通用卷 + 1 个史料层级交叉视图 · %s · 词条全部来自站内已有内容，由 <code>ops/gen_glossary.py</code> 统一生成</div>
    </div>

    <div class="section" id="howto">
        <h2>🔎 怎么用这一页（为什么是双视图）</h2>
        <div class="definition-box">
            <h4>📝 分卷规则</h4>
            <p>① <strong>主视图按朝代分卷</strong>，覆盖从先秦到民国的 14 个历史朝代，与门户时期导航一一对应：从某个朝代进来，就能顺着找到该朝的术语；新中国「以史通今」的结构术语归入跨卷通用卷；<br>
            ② <strong>跨朝代的制度</strong>（均田制、府兵制、两税法、三省六部）不重复定义，在首创卷写清、后续卷用「参见」互链，保住连贯性；<br>
            ③ <strong>不属于任何一朝的结构术语</strong>（时期矩阵、史料四层等）单列「跨卷通用」卷，不硬塞进朝代。</p>
        </div>
        <div class="warning-box">
            <h4>⚠️ 按朝代分卷有一个代价，这里补回来</h4>
            <p>朝代切开之后，「正史 / 稗史 / 话本」这条层级线索会被打散到各卷——牵羊礼（清末伪书）与昏德公（正史）会并排出现。<br>
            所以：<strong>每条都带层级徽章</strong>，并另设 <a href="#level-index">「按史料层级查」交叉视图</a>，把同一层级的词重新聚在一起。两套视图看同一批词条，不新增第二个入口。</p>
        </div>
        <div class="definition-box">
            <h4>📦 容量规则：某一卷涨到 40 条以上怎么办</h4>
            <p><strong>自动拆成独立子页，而不是让总页无限膨胀。</strong>生成器按卷统计词条数，单卷达到 40 条（含）即生成 <code>atlas/glossary-&lt;卷id&gt;.html</code>；总页该卷保留卷首、原锚点、词条速览与一键入口，从任何地方点过来的旧链接都不会断。<br>
            子页自带面包屑、卷内目录、层级分布与三处返回；词条里的「参见某卷」、分卷导航、按史料层级查的词条链接，全部按「目标卷是否已拆」自动改写成跨页或页内链接。<br>
            <strong>读者只需要记住一个入口</strong>：术语词典总索引。卷是否被拆、拆了几卷，由数据量决定，不需要手动决定。</p>
        </div>
        <div class="highlight-box">
            <h4>⚡ 最容易被问到的两条（都在 <a href="%s">宋卷</a>）</h4>
            <p><strong><a href="../song/jingkang.html#concept-qianyang">牵羊礼</a></strong>（正史无此事，细节出清末伪书）与 <strong><a href="../song/jingkang.html#concept-liujia">六甲法</a></strong>（正史有载，直接导致开封城破）——这两条层级差距最大，建议先读。</p>
        </div>
    </div>

    <div class="section" id="vol-nav">
        <h2>🗂️ 分卷导航（点朝代直达本页对应卷）</h2>
        <div class="definition-box">
            <p style="line-height:2.1;">%s</p>
        </div>
        <p style="color:var(--text-gray);font-size:0.9em;">卷序与门户「探索朝代」一致；带「参见」的词条可跳到该制度首创或被改造的朝代卷。</p>
    </div>
''' % (total, cap_note, vol_href('song', split), ' ｜ '.join(nav_links)))

    # 各卷：未达阈值内嵌全文；已达阈值只留卷首入口 + 词条速览（原 id 保留，链接不失效）
    for v in V:
        vid = v['id']
        parts.append('    <div class="section" id="vol-%s">\n' % vid)
        parts.append('        <h2>📜 %s · %s <span style="font-size:0.6em;color:var(--text-gray);font-weight:400;">%s</span></h2>\n'
                     % (('卷 ' + v['num']) if v['num'].isdigit() else '附卷', v['name'], v['era']))
        parts.append('        <p style="color:var(--text-gray);font-size:0.92em;margin-bottom:14px;">%s</p>\n' % v['note'])
        if vid in split:
            cnt = vol_count(v)
            sub = vol_href(vid, split)
            vol_label = ('卷 ' + v['num']) if v['num'].isdigit() else '附卷'
            parts.append('        <div class="highlight-box">\n')
            parts.append('            <h4>📦 本卷已达 %d 条，已拆为独立子页</h4>\n' % cnt)
            parts.append('            <p>为避免总页过长，全部词条、卷内目录与层级分布已迁往 '
                         '<a href="%s"><strong>%s · %s（独立页）</strong></a>。<br>'
                         '本页保留卷首入口与原锚点，从别处点「%s卷」仍落在这里，再一键进入子页，<strong>链接不失效</strong>。</p>\n'
                         % (sub, vol_label, v['name'], v['name']))
            parts.append('        </div>\n')
            quick = []
            for ti, (title, rows) in enumerate(v['tables']):
                for ri, row in enumerate(rows, 1):
                    tid = 't-%s-%d-%d' % (vid, ti + 1, ri)
                    quick.append('<a href="%s">%s</a>' % (term_href(vid, tid, split), row[0]))
            parts.append('        <p style="color:var(--text-gray);font-size:0.9em;line-height:2;">本卷 %d 条速览：%s</p>\n'
                         % (cnt, ' · '.join(quick)))
            parts.append('    </div>\n')
            continue
        parts.append(render_tables(v, split))
        parts.append('    </div>\n')

    # 史料层级交叉视图
    parts.append('''    <div class="section" id="level-index">
        <h2>⚖️ 按史料层级查（同一批词条的第二种视图）</h2>
        <p style="color:var(--text-gray);font-size:0.92em;">朝代卷把词分开了，这里把它们按可信度重新聚起来。点词条名跳回上面的朝代卷。</p>
        <div class="comparison-table">
        <table>
        <thead><tr><th>层级</th><th>怎么读</th><th>该层词条（含补充示例）</th></tr></thead>
        <tbody>
''')
    # 收集各层词条
    by_level = {}
    for v in V:
        for ti, (_, rows) in enumerate(v['tables']):
            for ri, row in enumerate(rows, 1):
                by_level.setdefault(row[3], []).append(
                    (row[0], 't-%s-%d-%d' % (v['id'], ti + 1, ri), v['name'], v['id']))
    order = ['A', 'B', 'C', 'D', 'S']
    howto = {
        'A': '正史、律典、简牍与制度史可考，可放心引用',
        'B': '存疑记载或近年被证伪的伪书；只作「据某书」呈现，不可当史实',
        'C': '小说话本与文学演绎，不作史实，仅用于说明传说如何形成',
        'D': '后世记忆、诗词符号与当代学术新解，需标明争议',
        'S': '描述知识库自身的结构与方法，不是史料',
    }
    for lv in order:
        items = by_level.get(lv, [])
        links = []
        for name, tid, vname, vid in items:
            links.append('<a href="%s">%s</a><span style="color:var(--text-gray);font-size:0.8em;">(%s)</span>'
                         % (term_href(vid, tid, split), name, vname))
        for name, note, href in LEVEL_EXTRA.get(lv, []):
            links.append('<a href="%s">%s</a><span style="color:var(--text-gray);font-size:0.8em;">（%s）</span>' % (href, name, note))
        parts.append('        <tr><td><strong>%s</strong><br><span style="font-size:0.85em;">%d 项</span></td>'
                     '<td>%s</td><td style="line-height:2;">%s</td></tr>\n'
                     % (level_badge(lv), len(items) + len(LEVEL_EXTRA.get(lv, [])), howto[lv], ' · '.join(links)))
    parts.append('''        </tbody></table>
        </div>
        <div class="example-box">
            <h4>💡 这一层最想留下的一课</h4>
            <p>「牵羊礼」与「六甲法」看起来都是靖康故事里的怪力乱神，但前者出自清末伪书、后者白纸黑字在《宋史·钦宗本纪》里。<strong>不分层，就会把小说当档案。</strong></p>
        </div>
    </div>

    <div class="section" id="maintain">
        <h2>➕ 维护规则（快而不乱）</h2>
        <div class="example-box">
            <h4>💡 新增词条只需三步</h4>
            <p>① 在 <code>ops/gen_glossary.py</code> 的 <code>VOLUMES</code> 里，找到对应朝代卷，按「词条 / 定义 / 出处 / 层级 / 回链」追加一行，<strong>不新造页面样式</strong>；<br>
            ② 重跑 <code>python ops/gen_glossary.py</code>，页面、词条总数、分卷导航、层级交叉视图会一起重新生成（避免手写数字对不上）；<br>
            ③ 跑 <code>python ops/kb_check.py --strict atlas/glossary.html</code> 验完链接、锚点、闭合、占位符再推。</p>
        </div>
        <div class="definition-box">
            <h4>📦 容量规则（某一卷涨到 40 条以上怎么办）</h4>
            <p><code>SPLIT_THRESHOLD = 40</code>：某卷词条数达到 40 条，重跑生成器自动产出 <code>atlas/glossary-&lt;卷id&gt;.html</code>，总页该卷变为「入口 + 速览」。<br>
            ① <strong>不手工拆文件</strong>：子页的面包屑、速查、卷内目录、层级分布、三处返回全由模板生成；<br>
            ② <strong>不手工改链接</strong>：分卷导航、词条「参见」、层级视图的词条链接，按目标卷是否已拆自动改写；<br>
            ③ 总页保留 <code>id="vol-xxx"</code>，外部旧链接不失效；<br>
            ④ 某卷降回 40 条以下时重跑会自动回收子页，不留空壳。</p>
        </div>
        <div class="definition-box">
            <h4>📝 归卷判定（遇到跨界词怎么办）</h4>
            <p>制度在哪个朝代<strong>首创或定型</strong>就归哪卷，后续朝代只写「参见」不重复定义；跨整条时间轴的结构词归「跨卷通用」；一个词若同时有古礼与后世伪托两层（如牵羊礼），在出处列把两层都写出来，层级按「靖康细节」这一层取。</p>
        </div>
    </div>

        <div class="footer-nav">
            <a href="../index.html" class="back-btn">知识库首页</a>
            <a href="../quanshitong.html" class="back-btn">全史通门户</a>
            <a href="index.html" class="back-btn">线索总览</a>
        </div>
        <div class="copyright">
            <p>飞飞的知识库 · 全史通 · 统一导航层</p>
            <p>按朝代分卷于 2026 年 12 月 9 日 · 与时期矩阵、纵贯线索、深度专题共用同一套样式与面包屑</p>
        </div>
    </div>
    <script src="../common.js"></script>
</body>
</html>
''')
    files[GLOSSARY_MAIN] = ''.join(parts)
    for v in V:
        if v['id'] in split:
            files['glossary-%s.html' % v['id']] = build_volume_page(v, split, V, threshold)
    return files


def build_volume_page(v, split, V=None, threshold=SPLIT_THRESHOLD):
    """单卷独立子页：面包屑 / 速查 / 卷内目录 / 全部词条 / 层级分布 / 三处返回。"""
    vid = v['id']
    cnt = vol_count(v)
    vol_label = ('卷 ' + v['num']) if v['num'].isdigit() else '附卷'
    full = '%s · %s' % (vol_label, v['name'])
    toc = []
    for ti, (title, rows) in enumerate(v['tables']):
        toc.append('<a href="#tbl-%d">%s（%d 条）</a>' % (ti + 1, title, len(rows)))
    toc.append('<a href="#vol-levels">本卷层级分布</a>')
    lv_count = {}
    for _, rows in v['tables']:
        for row in rows:
            lv_count[row[3]] = lv_count.get(row[3], 0) + 1
    lv_rows = ' · '.join('%s %d 条' % (level_badge(lv), lv_count[lv])
                         for lv in ['A', 'B', 'C', 'D', 'S'] if lv in lv_count)
    return '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, maximum-scale=5.0, user-scalable=yes">
<title>%s · 术语词典分卷 - 全史通 | 飞飞的知识库</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=Noto+Sans+SC:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../common.css">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<div class="progress-bar" id="progressBar"></div>
<nav class="nav">
    <a href="index.html" class="logo">🧵 全史通 · 导航层</a>
    <button class="nav-toggle" aria-label="菜单">☰</button>
    <div>
        <a href="../quanshitong.html">全史通门户</a>
        <a href="index.html">线索总览</a>
        <a href="tax-line.html">赋税两千年</a>
        <a href="deep-topics.html">深度专题</a>
        <a href="glossary.html" class="active">术语词典</a>
        <a href="roadmap.html">扩充路线图</a>
    </div>
</nav>
<div class="container">
    <div class="header">
        <div class="breadcrumb">
            <a href="../index.html">网站首页</a> &gt; <a href="../quanshitong.html">全史通</a> &gt; <a href="index.html">纵贯线索</a> &gt; <a href="glossary.html">术语词典</a> &gt; %s
        </div>
        <h1>📜 %s <span style="font-size:0.55em;color:var(--text-gray);font-weight:400;">%s</span></h1>
        <p style="color: var(--text-gray); font-style: italic;">%s</p>
        <div style="margin-top:10px;color:var(--text-gray);font-size:0.9em;">本卷 <strong>%d 条</strong> · %d 个小节 · 单卷达 %d 条自动由 <code>ops/gen_glossary.py</code> 拆出，总索引在 <a href="glossary.html">术语词典</a></div>
    </div>

    <div class="section" id="vol-%s">
        <h2>🧭 本页速查</h2>
        <div class="highlight-box">
            <h4>📦 为什么这一卷单独成页</h4>
            <p>总索引按朝代分卷，单卷词条达到 %d 条即自动拆成独立子页，避免总页过长。总索引里仍保留本卷入口与原锚点，旧链接不会失效。<br>
            <a href="glossary.html#vol-%s"><strong>← 回总索引看本卷入口</strong></a> ｜ <a href="glossary.html#level-index">按史料层级查全站词条</a></p>
        </div>
        <div class="definition-box">
            <h4>📑 卷内目录</h4>
            <p style="line-height:2.1;">%s</p>
        </div>
    </div>

    <div class="section" id="vol-tables">
        <h2>📖 %s · 全部词条</h2>
%s
    </div>

    <div class="section" id="vol-levels">
        <h2>⚖️ 本卷层级分布</h2>
        <div class="definition-box">
            <p>按朝代分卷会把「正史 / 稗史 / 话本」打散，所以子页也保留层级口径：%s。<br>
            全站同层级的词请回 <a href="glossary.html#level-index">总索引 · 按史料层级查</a>。</p>
        </div>
    </div>

        <div class="footer-nav">
            <a href="glossary.html" class="back-btn">← 术语词典总索引</a>
            <a href="../quanshitong.html" class="back-btn">全史通门户</a>
            <a href="index.html" class="back-btn">线索总览</a>
            <a href="../index.html" class="back-btn">知识库首页</a>
        </div>
        <div class="copyright">
            <p>飞飞的知识库 · 全史通 · 术语词典分卷</p>
            <p>由 ops/gen_glossary.py 自动生成 · 与总索引共用同一套词条数据与样式</p>
        </div>
    </div>
    <script src="../common.js"></script>
</body>
</html>
''' % (full, full, full, v['era'], v['note'], cnt, len(v['tables']), threshold,
       vid, threshold, vid, ' ｜ '.join(toc), full, render_tables(v, split, in_subpage=True), lv_rows)


if __name__ == '__main__':
    files = build()
    atlas = os.path.join(ROOT, 'atlas')
    for name, html in files.items():
        path = os.path.join(atlas, name)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(html)
        print('OK  %-34s %6d B' % (name, len(html.encode('utf-8'))))
    # 回收：曾拆过、现降回阈值以下的孤儿子页（只删本生成器自产且卷 id 合法的文件）
    keep = set(files) - {GLOSSARY_MAIN}
    valid_ids = {v['id'] for v in VOLUMES}
    for fn in sorted(os.listdir(atlas)):
        m = re.match(r'^glossary-([a-z0-9_-]+)\.html$', fn)
        if m and m.group(1) in valid_ids and fn not in keep:
            os.remove(os.path.join(atlas, fn))
            print('CLEAN 回收孤儿子页 %s' % fn)
    total = sum(vol_count(v) for v in VOLUMES)
    sp = split_ids(VOLUMES)
    print('    卷数 %d（14 朝代 + 1 通用） / 词条 %d 条 / 阈值 %d / 已拆 %d 卷'
          % (len(VOLUMES), total, SPLIT_THRESHOLD, len(sp)))
