#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
切换统一交互层的作用域：pilot（样板页）→ all（全部引用 common.js 的页面）。

用法：
    python ops/ui_scope.py            # 查看当前作用域
    python ops/ui_scope.py --all      # 铺开到全站
    python ops/ui_scope.py --pilot    # 回滚到样板

只改 common.js 中的一行常量，字节级往返保留原行尾；幂等，重复执行不产生变化。
"""
import sys

TARGET = 'common.js'
OLD_ALL = "    var KB_UI_SCOPE = 'pilot';"
NEW_ALL = "    var KB_UI_SCOPE = 'all';"


def current(src):
    if NEW_ALL in src:
        return 'all'
    if OLD_ALL in src:
        return 'pilot'
    return 'UNKNOWN'


def main():
    with open(TARGET, 'rb') as f:
        raw = f.read()
    src = raw.decode('utf-8')
    cur = current(src)
    if cur == 'UNKNOWN':
        print('ERROR: common.js 中未找到 KB_UI_SCOPE 常量，拒绝修改')
        return 2

    args = sys.argv[1:]
    if not args:
        print('当前作用域: %s' % cur)
        return 0

    if args[0] == '--all':
        want, old, new = 'all', OLD_ALL, NEW_ALL
    elif args[0] == '--pilot':
        want, old, new = 'pilot', NEW_ALL, OLD_ALL
    else:
        print('未知参数 %s（可用 --all / --pilot）' % args[0])
        return 2

    if cur == want:
        print('当前已是 %s，无需改动（幂等）' % want)
        return 0

    assert src.count(old) == 1, '期望唯一命中: %r，实际 %d' % (old, src.count(old))
    out = src.replace(old, new, 1)
    assert current(out) == want, '替换后作用域校验失败'
    with open(TARGET, 'wb') as f:
        f.write(out.encode('utf-8'))
    print('OK  %s → %s（仅改 1 行）' % (cur, want))
    return 0


if __name__ == '__main__':
    sys.exit(main())
