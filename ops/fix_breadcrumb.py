# -*- coding: utf-8 -*-
"""
批量补「面包屑返回路径」——幂等 / 只做安全插入 / 不改正文
=========================================================
背景：历史风格项里大量页面只是缺 breadcrumb。本工具只对「结构安全」的页插入，
      遇到 div 不平衡、container 不唯一、已有面包屑的情况一律跳过，绝不猜着修。

用法:
    python ops/fix_breadcrumb.py --dry-run           # 只列出会改哪些页
    python ops/fix_breadcrumb.py --limit 10          # 最多补 10 个页（默认 10）
    python ops/fix_breadcrumb.py --limit 10 --verbose

范围：仅限 15 个时期目录下的 HTML；不触碰 finance / guns / xixi / atlas / ops 等。
插入后立刻校验 div 开闭平衡，不平衡则回滚该文件。
"""
import os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = 'margin:16px 0 0;font-size:0.88em;color:var(--text-gray);'
PERIODS = {
    'xianqin': '先秦', 'qin': '秦', 'han': '汉', 'sanguo': '三国', 'jin': '晋',
    'nanbeichao': '南北朝', 'sui': '隋', 'tang': '唐', 'wudai': '五代',
    'song': '宋', 'yuan': '元', 'ming': '明', 'qing': '清', 'minguo': '民国',
    'xinz': '新中国',
}
TOPICS = {
    'institution': '国家机构', 'military': '军政制度', 'tax': '税收政策',
    'law': '法律制度', 'life': '百姓生活', 'class': '社会阶级',
    'foreign': '对外关系', 'price': '物价参考', 'events': '历史大事记',
    'figures': '关键人物', 'diary': '穿越体验',
}


def crumb(items):
    c = '<div class="breadcrumb" style="' + STYLE + '">' + ' &gt; '.join(items) + '</div>'
    assert c.startswith('<div class="breadcrumb"') and c.endswith('</div>'), '面包屑不完整'
    return c


def div_balance(s):
    return len(re.findall(r'<div\b', s)), len(re.findall(r'</div>', s))


def candidates():
    out = []
    for d in PERIODS:
        for f in sorted(glob.glob(os.path.join(ROOT, d, '*.html'))):
            s = open(f, 'rb').read().decode('utf-8')
            if 'breadcrumb' in s:
                continue
            if s.count('<div class="container">') != 1:
                continue
            o, c = div_balance(s)
            if o != c:
                continue
            out.append(f)
    return out


def items_for(rel):
    d, base = rel.split('/')
    home = '<a href="../index.html">网站首页</a>'
    portal = '<a href="../quanshitong.html">全史通</a>'
    if base == 'index.html':
        return [home, portal, PERIODS[d]]
    key = base[:-5]
    period = '<a href="index.html">%s</a>' % PERIODS[d]
    return [home, portal, period, TOPICS.get(key, key)]


def main():
    dry = '--dry-run' in sys.argv
    verbose = '--verbose' in sys.argv
    limit = 10
    if '--limit' in sys.argv:
        i = sys.argv.index('--limit')
        if i + 1 < len(sys.argv):
            limit = int(sys.argv[i + 1])
    cand = candidates()
    print('可安全补面包屑的页: %d 个，本轮取前 %d 个%s'
          % (len(cand), min(limit, len(cand)), '（dry-run，不写入）' if dry else ''))
    if verbose:
        for f in cand[:limit]:
            print('   ', os.path.relpath(f, ROOT).replace('\\', '/'))
    done = []
    for f in cand[:limit]:
        raw = open(f, 'rb').read()
        s = raw.decode('utf-8')
        nl = '\r\n' if '\r\n' in s else '\n'
        rel = os.path.relpath(f, ROOT).replace('\\', '/')
        c = crumb(items_for(rel))
        s2 = s.replace('<div class="container">', '<div class="container">' + nl + c, 1)
        o, cc = div_balance(s2)
        assert o == cc, rel + ' 插入后 div 不平衡，已跳过'
        if not dry:
            open(f, 'wb').write(s2.encode('utf-8'))
        done.append(rel)
        print('  OK  %-28s %d B → %d B' % (rel, len(raw), len(s2.encode('utf-8'))))
    print('本轮补面包屑 %d 个页。重跑会自动跳过已补的页（幂等）。' % len(done))


if __name__ == '__main__':
    main()
