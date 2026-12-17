#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""gen_closeout.py — U24 建成销项第 11 套机制（收口批）：出处核对 / 逐条回链精读。

与前十批不同：不铺大块原文、不堆字数，只给每页补一组「可核验的最小必要内容」：
  ① 同题跨期 15 条逐条回链  ② 本时期 11 主题 + 门户 12 条回链
  ③ 3 条站内原文逐字摘录（data-src 反查）+ 逐条回链  ④ 史料分层与争议边界  ⑤ 接着读
口径（时期 / 主题 / 名称）一律从 kb-config.js 读，不改 kb-config.js。
幂等：CLOSEOUT:START/END 区块整块替换；bytes 级插入，按每页自身行尾，不归一整页。
"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from closeout_corpus import DATA

MARK_START = '<!-- CLOSEOUT:START -->'
MARK_END   = '<!-- CLOSEOUT:END -->'

cfg = open(os.path.join(ROOT,'kb-config.js'), encoding='utf-8', errors='ignore').read()
ps, ts, spe = cfg.find('var PERIODS'), cfg.find('var TOPICS'), cfg.find('var SPECIALS')
PERIODS = re.findall(r"id:\s*'([a-z]+)'\s*,\s*name:\s*'([^']+)'", cfg[ps:ts])
TOPICS  = re.findall(r"id:\s*'([a-z]+)'\s*,\s*name:\s*'([^']+)'\s*,\s*file:\s*'([a-z]+\.html)'", cfg[ts:spe])
PN = dict(PERIODS)
TN = dict((i, n) for i, n, f in TOPICS)
TF = dict((i, f) for i, n, f in TOPICS)
TOPIC_OF_FILE = dict((f, i) for i, n, f in TOPICS)


def build_block(rel):
    period, fname = rel.split('/')
    topic = TOPIC_OF_FILE[fname]
    L = []
    L.append(MARK_START)
    L.append('<div class="section" id="closeout">')
    L.append('<h2>📚 出处与读法：这一页在全史通里怎么查</h2>')
    L.append('<p>本块是建成收口的阅读导引：把本页主题放回全站同一主题的纵向序列，并给出本时期其余主题的横向入口。下方摘录逐字取自站内原文、每条回链来源页；串讲只说明怎么读，不替原文下结论，也不新增史实。</p>')

    L.append('<h2>🔗 同题跨期：各时期的《%s》</h2>' % TN[topic])
    L.append('<p>按时期顺序逐条回链，可对照同一主题在不同朝代的讲法：</p>')
    L.append('<ul>')
    for pid, pname in PERIODS:
        L.append('<li><a href="../%s/%s">%s · %s</a></li>' % (pid, fname, pname, TN[topic]))
    L.append('</ul>')

    L.append('<h2>🧭 本时期其余主题与门户</h2>')
    L.append('<p>同一时期的制度、生活、物价与大事件互为背景，逐条回链如下：</p>')
    L.append('<ul>')
    L.append('<li><a href="../%s/index.html">%s · 时期门户</a></li>' % (period, PN[period]))
    for tid, tname, tf in TOPICS:
        L.append('<li><a href="../%s/%s">%s · %s</a></li>' % (period, tf, PN[period], tname))
    L.append('</ul>')

    L.append('<h2>🧾 站内原文精读（逐字摘录 · 逐条回链）</h2>')
    L.append('<p>下列段落逐字摘自站内其他时期的同主题页，作为纵向对照的读本；它们不是本朝史实。</p>')
    for x in DATA[rel]:
        src = x['src']
        L.append('<div class="section" data-src="%s">' % src)
        L.append('<h3>%s · <a href="%s">打开来源页 →</a></h3>' % (x['name'], src))
        L.append('<p>%s</p>' % x['text'])
        L.append('<p style="font-size:0.88em;">逐字摘自 <a href="%s">%s</a>；此处只作对照阅读。</p>' % (src, src))
        L.append('</div>')

    L.append('<h2>⚖️ 史料分层与争议边界</h2>')
    L.append('<p>站内材料分四层：A 正史、B 存疑或伪书、C 小说话本、D 后世记忆与学术新解；分期有分歧的说法并列标注「有争议」。凡属小说话本、后世追述或文学体验的段落，不当作律条、诏令与统计数字引用；本页正文与上方摘录均为站内原文，引用时请回链核对来源页。</p>')
    L.append('<p>四条史实边界按站内统一口径：唐以前两餐、宋以后三餐且无炒菜；美洲作物不入明前；棉花布宋元后才普及。涉及餐制、作物、衣料的说法，先对照相应主题页再判断。术语查 <a href="../atlas/glossary.html">术语词典</a>，演变线索走 <a href="../atlas/index.html">纵贯线索层</a>。</p>')

    L.append('<h2>🧩 接着读</h2>')
    L.append('<p>可从本页面包屑回到 <a href="../%s/index.html">%s门户</a>，再沿上方同题跨期序列逐页对照；只找某一页时用 <a href="../atlas/full-index.html">全站索引</a> 或 <a href="../search.html">站内检索</a>。</p>' % (period, PN[period]))
    L.append('</div>')
    L.append(MARK_END)
    return L


def eol_of(b):
    i = b.find(b'\n')
    if i>0 and b[i-1:i]==b'\r': return b'\r\n'
    return b'\n'


def inject(rel):
    p = os.path.join(ROOT, rel)
    b = open(p, 'rb').read()
    eol = eol_of(b)
    block = (eol.join(x.encode('utf-8') for x in build_block(rel)) + eol)
    # 幂等：已有区块则整块替换（含其尾随换行），纯 bytes 正则不碰其他字节
    if MARK_START.encode() in b:
        b2 = re.sub(rb'<!--\s*CLOSEOUT:START\s*-->[\s\S]*?<!--\s*CLOSEOUT:END\s*-->\r?\n?',
                    lambda m: block, b, count=1)
        if b2 == b:
            return 'IDENTICAL'
        open(p,'wb').write(b2)
        return 'REPLACED'
    # 首次注入：在 <footer 行之前按行首插入，绝不切开已有行
    m = re.search(rb'(?m)^[ \t]*<footer', b)
    if not m:
        raise RuntimeError('no <footer anchor: ' + rel)
    b2 = b[:m.start()] + block + b[m.start():]
    open(p,'wb').write(b2)
    return 'INSERTED'


def main():
    for rel in sorted(DATA):
        print('%-24s %s' % (rel, inject(rel)))

if __name__ == '__main__':
    main()
