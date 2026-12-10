#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
全史通 / 知识库 一键体检工具
用法:
    python ops/kb_check.py                    # 全量体检（历史问题标 WARN）
    python ops/kb_check.py --strict 文件...   # 指定文件的问题算 FAIL（本轮改动用）
检查项: 标签闭合 / 内链可达 / 锚点命中 / 面包屑 / viewport / 共享样式 /
        占位符 / 下划线前缀禁忌 / 门户与注册表元数据一致 / 规模统计
退出码 0 = 通过, 1 = 有 FAIL
"""
import os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

TAGS = ['div', 'table', 'tr', 'td', 'p', 'a', 'section', 'ul', 'li', 'h2']
PLACEHOLDERS = ['TODO', '占位文本', 'Lorem ipsum', 'lorem', 'XX占位', '待填占位']
SKIP_DIRS = {'.git', 'node_modules'}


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
    # 2. 占位符
    for k in PLACEHOLDERS:
        if k in s:
            issues.append('残留占位符 ' + k)
    # 3. 基础结构（仅对内容页要求；探针/首页等允许例外，故仅提示）
    if 'viewport' not in s:
        issues.append('缺 viewport（移动端）')
    # 入口 / 门户页本身就是导航起点，按第 3 项「首页允许例外」的原意豁免
    ENTRY_PAGES = {'index.html', 'quanshitong.html'}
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


def site_config():
    """从 kb-config.js 单一真源解析口径，避免体检脚本再硬编码 14/169 之类数字。"""
    s = read('kb-config.js')

    def ids(varname):
        m = re.search(r'var ' + varname + r' = \[(.*?)\n    \];', s, re.S)
        return re.findall(r"id: '([^']+)'", m.group(1)) if m else []

    return {'periods': ids('PERIODS'), 'topics': ids('TOPICS'),
            'specials': ids('SPECIALS'), 'threads': ids('THREADS')}


def check_meta():
    issues = []
    q = read('quanshitong.html')
    r = read('kb-registry.js')
    cfg = site_config()
    np = len(cfg['periods'])
    npage = np * (len(cfg['topics']) + 1) + len(cfg['specials'])
    if not cfg['periods'] or not cfg['topics']:
        return ['无法从 kb-config.js 解析时期 / 主题清单']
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
    return issues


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

    meta = check_meta()
    total_zh = sum(zh_count(read(p)) for p in files)
    total_b = sum(os.path.getsize(p) for p in files)

    print('=' * 64)
    print('知识库一键体检  |  %d 个 HTML  |  %.2f MB  |  中文正文 %s 字'
          % (len(files), total_b / 1048576, format(total_zh, ',')))
    print('=' * 64)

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

    print('\n--- 元数据一致性 ---')
    if meta:
        for x in meta:
            print('   FAIL ' + x)
        fails += len(meta)
    else:
        _cfg = site_config()
        _np = len(_cfg['periods'])
        _npage = _np * (len(_cfg['topics']) + 1) + len(_cfg['specials'])
        print('   PASS 门户 %d 时期 / %d 页、统一导航分区、全部时期入口、注册表口径一致 ✓'
              % (_np, _npage))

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
