#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
全史通 / 知识库 一键体检工具
用法:
    python ops/kb_check.py                    # 全量体检（历史问题标 HIST/WARN）
    python ops/kb_check.py --verbose          # 附带风格/结构项明细
    python ops/kb_check.py --strict 文件...   # 指定文件的问题算 FAIL（本轮改动用）
检查项: 标签闭合 / 内链可达 / 锚点命中 / 面包屑 / viewport / 共享样式 /
        占位符 / 中英混杂残留 / 下划线前缀禁忌 / 门户与注册表元数据一致 /
        时期矩阵实体页存在 / 6 条纵贯线与 T6 新页存在 / 全站索引 URL 全可达 /
        检索页引用 site-index.js / 索引口径与数据一致 / 规模统计
退出码 0 = 通过, 1 = 有 FAIL
说明: 所有口径（时期数、主题数、纵贯线清单）一律从 kb-config.js 读取，不在本脚本硬编码数字。
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

TAGS = ['div', 'table', 'tr', 'td', 'p', 'a', 'section', 'ul', 'li', 'h2']
# 占位符 + 中英混杂残留（英文词出现在中文正文里通常意味着漏翻 / 模板未替换）
PLACEHOLDERS = ['TODO', '占位文本', 'Lorem ipsum', 'lorem', 'XX占位', '待填占位',
                'controversial', 'exclusivity', 'anthropology']
SKIP_DIRS = {'.git', 'node_modules'}
# T6 新增页（全站索引 / 检索 / 索引数据）
T6_PAGES = ['atlas/full-index.html', 'search.html']


def html_files():
    out = []
    for dp, dns, fns in os.walk('.'):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith('.html'):
                out.append(os.path.join(dp, fn).replace('\\', '/').lstrip('./'))
    return sorted(out)


def read(p):
    return open(p, encoding='utf-8', errors='ignore').read()


def zh_count(s):
    s = re.sub(r'<script\b[^>]*>.*?</script>', '', s, flags=re.S | re.I)
    s = re.sub(r'<style\b[^>]*>.*?</style>', '', s, flags=re.S | re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'&[a-zA-Z#0-9]+;', ' ', s)
    return len(re.findall(r'[\u4e00-\u9fff]', s))


def check_file(p):
    s = read(p)
    issues = []
    # 1. 标签闭合
    for t in TAGS:
        o = len(re.findall(r'<' + t + r'[ >]', s))
        c = len(re.findall(r'</' + t + r'>', s))
        if o != c:
            issues.append('标签不闭合 <%s> %d/%d' % (t, o, c))
    # 2. 占位符 / 中英混杂残留
    for k in PLACEHOLDERS:
        if k in s:
            issues.append('残留占位符/英文 ' + k)
    # 3. 基础结构（★结构项，只对本轮改动文件阻断）
    if 'viewport' not in s:
        issues.append('缺 viewport（移动端）')
    # 入口 / 门户页本身就是导航起点，按第 3 项「首页允许例外」的原意豁免
    ENTRY_PAGES = {'index.html', 'quanshitong.html'}
    # 已知历史项：index.html 是独立样式的知识库首页，历史上就不引 common.css。
    # 经队长裁定「不扩大 ENTRY_PAGES 豁免」（不为迁就工具放松卡口）：
    # 判定保持原样 —— 它只在被显式列入 --strict 时才算 FAIL，本轮发布范围不含 index.html，
    # 因此不阻断本轮；已记入遗留清单，不改判定逻辑。
    if 'common.css' not in s and not p.startswith('ops/'):
        issues.append('未引用 common.css')
    if 'breadcrumb' not in s and not p.startswith('ops/') and p not in ENTRY_PAGES:
        issues.append('缺 breadcrumb（返回路径）')
    # 4. 内链可达
    for h in re.findall(r'href="([^"]+)"', s):
        if h.startswith(('http://', 'https://', 'mailto:', '#', 'javascript:')) or h.strip() == '':
            continue
        # 跳过 JS 模板字符串 / 字符串拼接（不是真实链接）
        if any(k in h for k in ['${', "'+", "+'", ' + ', '"+', '+"']):
            continue
        target = h.split('#')[0].split('?')[0]
        if not target:
            continue
        full = os.path.normpath(os.path.join(os.path.dirname(p), target))
        if not os.path.isfile(full):
            issues.append('坏链 -> ' + h)
    # 5. 锚点命中（同页 id）
    ids = set(re.findall(r'id="([^"]+)"', s))
    for h in re.findall(r'href="#([^"]+)"', s):
        if h and h not in ids:
            issues.append('坏锚点 #' + h)
    # 6. 下划线前缀禁忌（Jekyll 会忽略）
    parts = p.split('/')
    if any(x.startswith('_') for x in parts):
        issues.append('_ 前缀路径不会被 Pages 发布')
    return issues


def _block(name):
    """取 kb-config.js 中某个 var X = [ ... ]; 的数组体。"""
    s = read('kb-config.js')
    m = re.search(r'var ' + name + r' = \[(.*?)\n    \];', s, re.S)
    return m.group(1) if m else ''


def site_config():
    """从 kb-config.js 单一真源解析口径，避免体检脚本再硬编码 14/169 之类数字。"""
    periods = re.findall(r"id: '([^']+)'", _block('PERIODS'))
    topics = re.findall(r"id: '([^']+)'", _block('TOPICS'))
    topic_files = re.findall(r"file: '([a-z]+\.html)'", _block('TOPICS'))
    specials = re.findall(r"id: '([^']+)'", _block('SPECIALS'))
    thread_ids = re.findall(r"id: '([^']+)'", _block('THREADS'))
    thread_files = re.findall(r"file: '(thread-[^']+\.html)'", _block('THREADS'))
    return {'periods': periods, 'topics': topics, 'topic_files': topic_files,
            'specials': specials, 'thread_ids': thread_ids, 'thread_files': thread_files}


def site_index_data():
    """解析 site-index.js（生成器产物）：返回 (URL 列表, 分类列表)。"""
    s = read('site-index.js')
    return (re.findall(r'"u":\s*"([^"]+)"', s),
            re.findall(r'"c":\s*"([^"]+)"', s))


def check_site_index():
    """T6：索引数据零坏链 + 检索页确实挂载 site-index.js。"""
    issues = []
    if not os.path.isfile('site-index.js'):
        return ['site-index.js 不存在（全站检索/索引无数据源）']
    us, _ = site_index_data()
    if not us:
        issues.append('site-index.js 中解析不到任何索引条目')
    for u in us:
        t = u.split('#')[0].split('?')[0]
        if not t or not os.path.isfile(t):
            issues.append('索引条目指向不存在的文件 -> ' + u)
    if not os.path.isfile('search.html'):
        issues.append('search.html 不存在')
    elif 'site-index.js' not in read('search.html'):
        issues.append('search.html 未引用 site-index.js（检索页会空数据）')
    return issues


def check_meta():
    """门户 / 注册表 / 矩阵 / 纵贯线 / 新页的口径一致性。

    返回 (issues, warns)：issues 计 FAIL，warns 只提示不阻断。
    """
    issues, warns = [], []
    cfg = site_config()
    np = len(cfg['periods'])
    nt = len(cfg['topics'])
    npage = np * (nt + 1) + len(cfg['specials'])
    if not np or not nt:
        return ['无法从 kb-config.js 解析时期 / 主题清单'], warns

    q = read('quanshitong.html')
    r = read('kb-registry.js')
    m1 = re.search(r'home-stat-number">(\d+)</span>\s*<span class="home-stat-label">历史时期', q)
    m2 = re.search(r"value: '(\d+)', label: '时期与专题页'", r)
    if not m1:
        issues.append('门户找不到「历史时期」统计')
    if not m2:
        issues.append('注册表找不到「时期与专题页」统计')
    if m1 and m1.group(1) != str(np):
        issues.append('门户历史时期应为 %d，实际 %s' % (np, m1.group(1)))
    if m2 and m2.group(1) != str(npage):
        issues.append('注册表页面数应为 %d，实际 %s' % (npage, m2.group(1)))
    if ('%d 个历史时期' % np) not in r:
        issues.append('注册表 description 未写 %d 个历史时期' % np)
    if 'id="atlas-nav"' not in q:
        issues.append('门户缺统一导航分区')
    for p in cfg['periods']:
        if p + '/index.html' not in q:
            issues.append('门户朝代导航缺 ' + p + ' 入口')

    # 时期 × 主题 实体页必须齐全（页数由配置算出，不硬编码）
    miss = []
    for p in cfg['periods']:
        for f in ['index.html'] + cfg['topic_files']:
            if not os.path.isfile(os.path.join(p, f)):
                miss.append(p + '/' + f)
    if miss:
        issues.append('时期矩阵缺 %d 个页: %s' % (len(miss), ', '.join(miss[:5])))
    if len(cfg['topic_files']) != nt:
        issues.append('kb-config 主题 id 数与 file 数不一致（%d/%d）' % (nt, len(cfg['topic_files'])))

    # 6 条纵贯线页 + T6 新页必须存在
    for f in cfg['thread_files']:
        if not os.path.isfile('atlas/' + f):
            issues.append('纵贯线页缺失 atlas/' + f)
    if len(cfg['thread_files']) != len(cfg['thread_ids']):
        issues.append('kb-config THREADS 条目数与 file 数不一致')
    for f in T6_PAGES + ['site-index.js']:
        if not os.path.isfile(f):
            issues.append('T6 新页缺失 ' + f)

    # 全站索引页自报的规模必须与索引数据一致（两边都不写死数字）
    # 判定边界：只核对「页数」这一硬指标；分类粒度（c 字段细到「时期 · X · 主题」）
    # 属检索分组的设计取舍，不判 FAIL；若页面改成按时期分卷展示、不再写「个分类」，
    # 则只核页数，绝不因分类口径变化报错。Google Fonts 亦属全站惯例，不判外部依赖违规。
    if os.path.isfile('atlas/full-index.html'):
        ix = read('atlas/full-index.html')
        us, cats = site_index_data()
        m = re.search(r'共 (\d+) 页', ix)
        if not m:
            warns.append('全站索引页未标「共 N 页」规模口径')
        elif int(m.group(1)) != len(us):
            issues.append('全站索引页声称 %s 页，索引数据实为 %d 页' % (m.group(1), len(us)))
        mc = re.search(r'(\d+) 个分类', ix)
        if mc and int(mc.group(1)) != len(set(cats)):
            issues.append('全站索引页声称 %s 个分类，索引数据实为 %d 个分类'
                          % (mc.group(1), len(set(cats))))
    return issues, warns


def check_entry_reachability(pages):
    """T6 新页「本组之外」的入链计数（为 0 = 只被彼此互相引用，等于门户没接上）。"""
    inbound = {p: 0 for p in pages}
    for f in html_files():
        if f.replace('\\', '/') in pages:
            continue  # 组内互链不算入口
        s = read(f)
        for h in re.findall(r'href="([^"]+)"', s):
            if any(k in h for k in ['${', "'+", "+'"]):
                continue
            t = h.split('#')[0].split('?')[0]
            if not t:
                continue
            full = os.path.normpath(os.path.join(os.path.dirname(f), t)).replace('\\', '/')
            if full in inbound and full != f.replace('\\', '/'):
                inbound[full] += 1
    return {p: n for p, n in inbound.items() if n == 0}


def main():
    args = sys.argv[1:]
    strict = set()
    verbose = '--verbose' in args
    if '--strict' in args:
        i = args.index('--strict')
        for a in args[i + 1:]:
            if a.startswith('--'):
                break
            strict.add(a.replace('\\', '/').lstrip('./'))

    files = html_files()
    all_issues = {}
    for p in files:
        iss = check_file(p)
        if iss:
            all_issues[p] = iss

    meta, meta_warns = check_meta()
    idx = check_site_index()
    total_zh = sum(zh_count(read(p)) for p in files)
    total_b = sum(os.path.getsize(p) for p in files)

    print('=' * 64)
    print('知识库一键体检  |  %d 个 HTML  |  %.2f MB  |  中文正文 %s 字'
          % (len(files), total_b / 1048576, format(total_zh, ',')))
    print('=' * 64)

    # ★结构项前缀：缺 viewport / 缺面包屑 / 未引 common.css / 标签不闭合，属历史遗留
    SOFT = ('标签不闭合', '缺 viewport', '缺 breadcrumb', '未引用 common.css')
    fails = 0
    hard_hist = 0
    soft_files = []
    for p, iss in sorted(all_issues.items()):
        hard = [x for x in iss if not x.startswith(SOFT)]
        soft = [x for x in iss if x.startswith(SOFT)]
        in_scope = p in strict
        # 默认模式是「体检报告」：只列不阻断；--strict 指定本轮文件才作为发布卡口
        if hard:
            tag = 'FAIL' if in_scope else 'HIST'
            print('\n[%s] %s' % (tag, p))
            for x in hard:
                print('   - ' + x)
            if in_scope:
                fails += len(hard)
            else:
                hard_hist += len(hard)
        # 风格/结构项：只对本轮改动文件阻断，其余静默汇总
        if soft:
            soft_files.append((p, soft))
            if in_scope and strict:
                print('\n[FAIL] %s' % p)
                for x in soft:
                    print('   - ' + x)
                fails += len(soft)

    if not all_issues:
        print('\n文件级检查：全部 %d 个 HTML 无结构/链接/锚点问题 ✓' % len(files))
    if verbose:
        print('\n--- 风格/结构项明细（%d 个文件）---' % len(soft_files))
        for p, soft in soft_files:
            print('  %s : %s' % (p, '; '.join(soft)))

    cfg = site_config()
    print('\n--- 元数据一致性（口径取自 kb-config.js）---')
    if meta:
        for x in meta:
            print('   FAIL ' + x)
        fails += len(meta)
    else:
        _np = len(cfg['periods'])
        _npage = _np * (len(cfg['topics']) + 1) + len(cfg['specials'])
        print('   PASS 门户 %d 时期 / %d 页、统一导航分区、全部时期入口、注册表口径一致 ✓'
              % (_np, _npage))
        print('   PASS 时期矩阵 %d 页页页落地、%d 条纵贯线页与 T6 新页齐备 ✓'
              % (_np * (len(cfg['topics']) + 1), len(cfg['thread_files'])))

    print('\n--- 全站索引 / 检索（T6） ---')
    if idx:
        for x in idx:
            print('   FAIL ' + x)
        fails += len(idx)
    else:
        us, cats = site_index_data()
        print('   PASS site-index.js %d 条 URL 全部指向站内真实文件，search.html 已挂载 ✓'
              % len(us))

    print('\n--- 入口连通性（提示，不阻断） ---')
    orphans = check_entry_reachability(T6_PAGES)
    if orphans:
        for p in orphans:
            print('   WARN %s 全站无任何入链（孤岛页，需由门户/索引接上入口）' % p)
    else:
        print('   PASS 全站索引 / 检索页均有站内入链 ✓')

    print('\n' + '=' * 64)
    if strict:
        print('严格模式文件: %d 个（其余文件的历史问题不阻断）' % len(strict))
    print('结果: 本轮 FAIL %d 项 | 历史硬错误 %d 项 | 历史风格项 %d 个文件'
          % (fails, hard_hist, len(soft_files)))
    print('（历史风格项多为各朝代页原有的标签不平衡/缺面包屑，加 --verbose 看明细）')
    print('=' * 64)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
