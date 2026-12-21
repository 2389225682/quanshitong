# -*- coding: utf-8 -*-
"""U25 第 12 套生产机制：引文核验清理（幂等，bytes 级，不归一整页行尾）。

职责：
  1) sanguo/law.html —— 更正「五、法律原文与白话翻译」的三个 example-box；
     注入 <!-- SOURCE-AUDIT:START/END --> 核验区块（插在 SOURCE-READER:END 之后）。
  2) health/2026-07.html —— 转义 <code> 内 5 处未转义的孤立 <style>（HTMLParser CDATA 根因）。

幂等判据一律用「状态」（标记存在性 / 目标串存在性 / 计数平衡），不用「位置」。
内容只取 ops/source_audit_corpus.py 的静态语料，不臆造。
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, 'ops')
import source_audit_corpus as C

MARK_START = '<!-- SOURCE-AUDIT:START -->'
MARK_END = '<!-- SOURCE-AUDIT:END -->'
AUDIT_RE = re.compile(
    rb'<!--\s*SOURCE-AUDIT:START\s*-->\r?\n[\s\S]*?<!--\s*SOURCE-AUDIT:END\s*-->\r?\n')
ANCHOR = b'<!-- SOURCE-READER:END -->\r\n'
BOX_RE = re.compile(
    rb'(            <div class="example-box">\r\n)([\s\S]*?)(\r\n            </div>)')


def esc(s):
    """语料均为纯中文/书名号文本，无 <>&，直接落盘；保留此函数便于反查口径一致。"""
    assert not any(ch in s for ch in '<>&'), '语料含需转义字符: ' + repr(s[:60])
    return s


def link(a):
    return '<a href="%s">%s</a>' % (a[0], a[1])


def build_box(rec):
    """生成 example-box 内部行（16 空格缩进，CRLF 由外层 join 负责）。"""
    L = []
    L.append('                <h4>📜 %s</h4>' % esc(rec['new_title']))
    L.append('                <p><strong>出处</strong>：%s　｜　<strong>层级</strong>：%s　｜　'
             '<strong>核对</strong>：%s</p>' %
             (esc(rec['cite']), esc(rec['layer']), esc(rec['verify'])))
    for q in rec['quotes']:
        L.append('                <p class="source-quote" data-audit-box="%s">「%s」</p>' %
                 (rec['key'], esc(q)))
    L.append('                <p><strong>白话</strong>：%s</p>' % esc(rec['paraphrase']))
    L.append('                <p><strong>更正与边界</strong>：%s</p>' % esc(rec['note']))
    L.append('                <p><strong>逐条回链</strong>：%s</p>' %
             ' ｜ '.join(link(a) for a in rec['links']))
    return '\r\n'.join(L)


def build_audit_block():
    """生成 SOURCE-AUDIT 区块（含 CRLF 尾换行）。"""
    L = [MARK_START, '<div class="section">',
         '<h2>🔍 引文核验：本页三段「原文」的出处与更正</h2>',
         '<p>%s</p>' % esc(C.INTRO)]
    for i, rec in enumerate(C.RECORDS):
        L.append('<h3>%s %s</h3>' % ('①②③'[i], esc(rec['new_title'])))
        L.append('<p data-audit="%s"><strong>出处</strong>：%s　｜　<strong>层级</strong>：%s　｜　'
                 '<strong>核对</strong>：%s</p>' %
                 (rec['key'], esc(rec['cite']), esc(rec['layer']), esc(rec['verify'])))
        L.append('<p><strong>核验结论</strong>：%s</p>' % esc(rec['note']))
        L.append('<p><strong>逐条回链</strong>：%s</p>' %
                 ' ｜ '.join(link(a) for a in rec['links']))
    L += ['<h2>🧭 本期逐条回链与同题跨期</h2>',
          '<p>下表按本期 11 主题与 15 时期的法律页逐条回链，点开即可对照，'
          '不臆造统计数字、不编造引文。</p>', '<ul>']
    for t in C.TOPICS:
        L.append('<li><a href="../sanguo/%s.html">三国%s</a></li>' %
                 (t, C.TOPIC_NAMES[t]))
    L += ['</ul>', '<p>同题跨期：15 时期法律制度逐条回链</p>', '<ul>']
    for p in C.PERIODS:
        L.append('<li><a href="../%s/law.html">%s法律制度</a></li>' %
                 (p, C.PERIOD_NAMES[p]))
    L += ['</ul>', '<h2>⚠️ 原文没说的，别替它说</h2>', '<ul>']
    for b in C.BOUNDARIES:
        L.append('<li>%s</li>' % esc(b))
    L += ['</ul>', '</div>', MARK_END]
    return ('\r\n'.join(L) + '\r\n').encode('utf-8')


def fix_boxes(b):
    n = 0
    def repl(m):
        nonlocal n
        body = m.group(2)
        for rec in C.RECORDS:
            if rec['old_title'].encode('utf-8') in body:
                if ('data-audit-box="%s"' % rec['key']).encode() in body:
                    return m.group(0)          # 状态判据：已处理
                n += 1
                return m.group(1) + build_box(rec).encode('utf-8') + m.group(3)
        return m.group(0)
    return BOX_RE.sub(repl, b), n


def main():
    # ---- 1) sanguo/law.html ----
    p = 'sanguo/law.html'
    b = open(p, 'rb').read()
    orig = b
    b, nb = fix_boxes(b)
    block = build_audit_block()
    if AUDIT_RE.search(b):
        b2 = AUDIT_RE.sub(lambda m: block, b, count=1)
        act = 'REPLACED' if b2 != b else 'IDENTICAL'
        b = b2
    else:
        assert ANCHOR in b, '插入锚点缺失'
        b = b.replace(ANCHOR, ANCHOR + block, 1)
        act = 'INSERTED'
    if b != orig:
        open(p, 'wb').write(b)
    print('%s: boxes=%d audit=%s bytes %d->%d' % (p, nb, act, len(orig), len(b)))

    # ---- 2) health/2026-07.html ----
    h = 'health/2026-07.html'
    hb = open(h, 'rb').read()
    hnb = hb.replace(b'<code><style></code>', b'<code>&lt;style&gt;</code>')
    hnb = hnb.replace(b'<code>grep -rn "<style>"</code>',
                      b'<code>grep -rn "&lt;style&gt;"</code>')
    if hnb != hb:
        open(h, 'wb').write(hnb)
        print('%s: ESCAPED bytes %d->%d, 残留 <style: %d' %
              (h, len(hb), len(hnb), hnb.count(b'<style')))
    else:
        print('%s: IDENTICAL (无待转义串)' % h)


if __name__ == '__main__':
    main()
