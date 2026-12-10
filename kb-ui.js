/**
 * kb-ui.js — 全史通统一交互层（渐进增强）
 *
 * 由 common.js 引导器加载。设计原则：
 *  1. 零 HTML 改动：所有 UI 运行时追加，页面文件一行不动；
 *  2. 幂等：重复 mount 不重复插入；
 *  3. 渐进增强：脚本或 CSS 加载失败，正文照常可读（目录 id 只加在没有 id 的标题上）；
 *  4. 不打架：检测到 kb-article.js 的 #toc / .mbtn / .article-toolbar 时跳过对应组件；
 *  5. 纯逻辑与 DOM 分离：parsePage / computeNav / buildTocModel 挂在 KBUI 上，
 *     可被 Node 直接单测，校验不依赖浏览器。
 */
(function (root, factory) {
    'use strict';
    var CFG = root.KB_CONFIG || null;
    var api = factory(CFG);
    root.KBUI = api;
    if (typeof module === 'object' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis, function (CFG) {
    'use strict';

    /* ==================== 纯逻辑（可 Node 单测） ==================== */

    /** 取相对站点根的路径：兼容线上 /quanshitong/...、本地 file:///...、以及无前缀路径 */
    function siteRel(pathname) {
        var p = String(pathname || '').replace(/\\/g, '/');
        var m = p.match(/(?:^|\/)quanshitong\/(.*)$/);
        var rel = m ? m[1] : p.replace(/^\/+/, '');
        return rel.split('?')[0].split('#')[0].replace(/^\/+/, '');
    }

    /** 从当前页回到站点根所需的前缀（如 atlas/x.html → '../'） */
    function relUp(pathname) {
        var rel = siteRel(pathname);
        var n = rel.split('/').length - 1;
        return n > 0 ? new Array(n + 1).join('../') : '';
    }

    /** 从 pathname 推断页面在「时期 × 主题」矩阵中的位置 */
    function parsePage(pathname, cfg) {
        cfg = cfg || CFG;
        if (!cfg) return null;
        var p = siteRel(pathname);
        var segs = p.split('/');
        var file = segs.pop() || '';
        var dir = segs.pop() || '';
        if (cfg.periodIds.indexOf(dir) < 0) return { period: null, topic: null, file: file, dir: dir, inMatrix: false };
        var base = file.replace(/\.html?$/i, '');
        if (base === 'index') return { period: dir, topic: 'index', file: file, dir: dir, inMatrix: true };
        var special = (cfg.specials || []).filter(function (s) { return s.id === base && s.period === dir; })[0];
        if (special) return { period: dir, topic: special.id, file: file, dir: dir, inMatrix: false, special: true };
        if (cfg.topicIds.indexOf(base) < 0) return { period: dir, topic: null, file: file, dir: dir, inMatrix: false };
        return { period: dir, topic: base, file: file, dir: dir, inMatrix: true };
    }

    /**
     * 计算前后页跳转。所有 href 相对「当前位于 <period>/<file>.html 的页面」。
     * 边界不回绕：先秦无上一朝、民国无下一朝，避免历史时间线被误读成循环。
     */
    function computeNav(loc, cfg) {
        cfg = cfg || CFG;
        if (!cfg || !loc || !loc.period) return null;
        var pi = cfg.periodIds.indexOf(loc.period);
        if (pi < 0) return null;
        var period = cfg.periods[pi];
        var nav = {
            periodId: loc.period,
            periodName: period.name,
            topicId: loc.topic,
            topicName: loc.topic === 'index' ? '时期门户' :
                (cfg.topics.filter(function (t) { return t.id === loc.topic; })[0] || {}).name || '',
            home: 'index.html',
            portal: '../quanshitong.html',
            siteHome: '../index.html',
            atlas: '../atlas/index.html',
            glossary: '../atlas/glossary.html',
            prevPeriod: null, nextPeriod: null,
            prevTopic: null, nextTopic: null
        };
        // 同主题跨时期（门户页用 index.html 自身）
        var tf = loc.topic === 'index' ? 'index.html' :
            (cfg.topics.filter(function (t) { return t.id === loc.topic; })[0] || {}).file;
        if (tf && loc.inMatrix) {
            if (pi > 0) {
                var pp = cfg.periods[pi - 1];
                nav.prevPeriod = { id: pp.id, name: pp.name, href: '../' + pp.id + '/' + tf,
                    label: '← ' + pp.name + ' · ' + nav.topicName };
            }
            if (pi < cfg.periods.length - 1) {
                var np = cfg.periods[pi + 1];
                nav.nextPeriod = { id: np.id, name: np.name, href: '../' + np.id + '/' + tf,
                    label: np.name + ' · ' + nav.topicName + ' →' };
            }
        }
        // 同时期跨主题（专题页与门户页也给出入口）
        var ti = cfg.topicIds.indexOf(loc.topic);
        if (ti < 0) ti = -1; // 门户/专题：从第一个主题开始
        if (ti >= 0 && cfg.topicIds.length) {
            if (ti > 0) {
                var pt = cfg.topics[ti - 1];
                nav.prevTopic = { id: pt.id, name: pt.name, href: pt.file, label: '← ' + pt.name };
            }
            if (ti < cfg.topicIds.length - 1) {
                var nt = cfg.topics[ti + 1];
                nav.nextTopic = { id: nt.id, name: nt.name, href: nt.file, label: nt.name + ' →' };
            }
        } else if (cfg.topicIds.length) {
            nav.nextTopic = { id: cfg.topics[0].id, name: cfg.topics[0].name,
                href: cfg.topics[0].file, label: cfg.topics[0].name + ' →' };
        }
        return nav;
    }

    /**
     * 从标题列表构建目录模型。headings: [{tag:'h2'|'h3', text, id}]
     * 返回 {items:[{id,text,level}], assigned:[{index,id}]}，
     * assigned 是运行时需要补到 DOM 上的 id（只补原本没有 id 的标题）。
     */
    function buildTocModel(headings, minCount) {
        minCount = minCount || 4;
        var hs = headings || [];
        if (hs.length < minCount) return { items: [], assigned: [], tooShort: true };
        var items = [], assigned = [], used = {};
        hs.forEach(function (h) {
            var id = h.id;
            if (!id) {
                id = 'kbui-sec-' + (items.length + 1);
                assigned.push({ index: h.index, id: id });
            }
            used[id] = true;
            items.push({ id: id, text: String(h.text || '').replace(/\s+/g, ' ').trim().slice(0, 80),
                level: h.tag === 'h3' ? 3 : 2 });
        });
        return { items: items, assigned: assigned, tooShort: false };
    }

    var api = {
        CFG: CFG,
        siteRel: siteRel,
        relUp: relUp,
        parsePage: parsePage,
        computeNav: computeNav,
        buildTocModel: buildTocModel,
        mount: null
    };

    /* ==================== DOM 部分（仅浏览器） ==================== */
    if (typeof document === 'undefined' || !CFG) return api;

    function el(tag, cls, html) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (html != null) e.innerHTML = html;
        return e;
    }
    function esc(s) {
        return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
            .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
    function a(href, text, cls) {
        return '<a href="' + esc(href) + '"' + (cls ? ' class="' + cls + '"' : '') + '>' + esc(text) + '</a>';
    }

    var state = { panel: null, mask: null, fab: null, dock: null, tocItems: [] };

    function openPanel(open) {
        if (state.panel) state.panel.classList.toggle('open', !!open);
        if (state.mask) state.mask.classList.toggle('open', !!open);
        if (state.fab) state.fab.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    function buildToc(root, scope) {
        if (document.getElementById('toc') || document.querySelector('.article-toolbar')) return; // 阅读型页已有自己的 TOC
        var hs = scope.querySelectorAll('h2, h3');
        if (!hs.length) return;
        var list = [];
        for (var i = 0; i < hs.length; i++) {
            list.push({ tag: hs[i].tagName.toLowerCase(), text: hs[i].textContent,
                id: hs[i].getAttribute('id') || '', index: i });
        }
        var model = buildTocModel(list, 4);
        if (model.tooShort) return;
        // 运行时补 id（不改文件，且只补原本没有的）
        model.assigned.forEach(function (x) {
            var h = hs[x.index];
            if (h && !h.getAttribute('id')) h.setAttribute('id', x.id);
        });
        state.tocItems = model.items;

        var mask = el('div', 'kbui-mask'); mask.id = 'kbui-mask';
        mask.addEventListener('click', function () { openPanel(false); });
        var panel = el('div', 'kbui-toc-panel'); panel.id = 'kbui-toc-panel';
        var head = el('div', 'kbui-toc-head');
        head.appendChild(el('span', '', '📑 本页目录'));
        var close = el('button', 'kbui-toc-close', '✕');
        close.setAttribute('aria-label', '关闭目录');
        close.addEventListener('click', function () { openPanel(false); });
        head.appendChild(close); panel.appendChild(head);
        var input = el('input', 'kbui-toc-search');
        input.type = 'search'; input.placeholder = '筛选章节…';
        input.setAttribute('aria-label', '筛选章节');
        panel.appendChild(input);
        var ul = el('ul', 'kbui-toc-list'); ul.id = 'kbui-toc-list';
        model.items.forEach(function (it) {
            var li = document.createElement('li');
            var link = el('a', it.level === 3 ? 'lv3' : '', esc(it.text));
            link.setAttribute('href', '#' + it.id);
            link.setAttribute('data-kbui-target', it.id);
            // 选中章节后立即收起面板，避免遮住正文
            link.addEventListener('click', function () { openPanel(false); });
            li.appendChild(link); ul.appendChild(li);
        });
        panel.appendChild(ul);
        input.addEventListener('input', function () {
            var q = this.value.trim().toLowerCase();
            var links = ul.querySelectorAll('a'), shown = 0;
            for (var j = 0; j < links.length; j++) {
                var hit = !q || links[j].textContent.toLowerCase().indexOf(q) >= 0;
                links[j].parentNode.style.display = hit ? '' : 'none';
                if (hit) shown++;
            }
            var empty = panel.querySelector('.kbui-toc-empty');
            if (!shown && !empty) panel.appendChild(el('div', 'kbui-toc-empty', '没有匹配的章节'));
            if (shown && empty) empty.remove();
        });
        var fab = el('button', 'kbui-toc-fab', '☰');
        fab.id = 'kbui-toc-fab'; fab.setAttribute('aria-label', '打开本页目录');
        fab.setAttribute('aria-expanded', 'false');
        fab.addEventListener('click', function () {
            openPanel(!state.panel.classList.contains('open'));
        });
        root.appendChild(mask); root.appendChild(panel); root.appendChild(fab);
        state.panel = panel; state.mask = mask; state.fab = fab;

        // 滚动高亮当前章节（节流）
        var ticking = false;
        function highlight() {
            var best = null, bestTop = -Infinity;
            for (var k = 0; k < model.items.length; k++) {
                var node = document.getElementById(model.items[k].id);
                if (!node) continue;
                var top = node.getBoundingClientRect().top;
                if (top <= 140 && top > bestTop) { bestTop = top; best = model.items[k].id; }
            }
            var links = ul.querySelectorAll('a');
            for (var m = 0; m < links.length; m++) {
                links[m].classList.toggle('active',
                    !!best && links[m].getAttribute('data-kbui-target') === best);
            }
            ticking = false;
        }
        window.addEventListener('scroll', function () {
            if (!ticking) { ticking = true; window.requestAnimationFrame(highlight); }
        }, { passive: true });
        document.addEventListener('keydown', function (e) { if (e.key === 'Escape') openPanel(false); });
    }

    function buildPager(nav, scope, hasContainer) {
        if (!nav) return;
        var box = el('div', 'kbui-pager'); box.id = 'kbui-pager';
        box.appendChild(el('p', 'kbui-pager-title', '🧭 继续读 · ' + esc(nav.periodName) + (nav.topicName ? ' / ' + esc(nav.topicName) : '')));
        var r1 = el('div', 'kbui-pager-row');
        r1.innerHTML = '<span class="kbui-row-label">同一主题，换一个时期</span>';
        if (nav.prevPeriod) r1.insertAdjacentHTML('beforeend',
            '<a href="' + esc(nav.prevPeriod.href) + '"><span class="kbui-sub">上一时期</span>' + esc(nav.prevPeriod.label) + '</a>');
        if (nav.nextPeriod) r1.insertAdjacentHTML('beforeend',
            '<a href="' + esc(nav.nextPeriod.href) + '"><span class="kbui-sub">下一时期</span>' + esc(nav.nextPeriod.label) + '</a>');
        if (!nav.prevPeriod && !nav.nextPeriod) r1.insertAdjacentHTML('beforeend', '<span class="kbui-toc-empty">时间线两端，无相邻时期</span>');
        box.appendChild(r1);
        var r2 = el('div', 'kbui-pager-row');
        r2.innerHTML = '<span class="kbui-row-label">同一时期，换一个主题</span>';
        if (nav.prevTopic) r2.insertAdjacentHTML('beforeend',
            '<a href="' + esc(nav.prevTopic.href) + '"><span class="kbui-sub">上一主题</span>' + esc(nav.prevTopic.label) + '</a>');
        if (nav.nextTopic) r2.insertAdjacentHTML('beforeend',
            '<a href="' + esc(nav.nextTopic.href) + '"><span class="kbui-sub">下一主题</span>' + esc(nav.nextTopic.label) + '</a>');
        box.appendChild(r2);
        var r3 = el('div', 'kbui-pager-row');
        // 门户页本身不重复给「回本朝门户」自指链接，改为回网站首页
        var homeLabel = nav.topicId === 'index' ? '🏠 网站首页' : '↑ ' + nav.periodName + '门户';
        var homeHref = nav.topicId === 'index' ? nav.siteHome : nav.home;
        r3.insertAdjacentHTML('beforeend',
            '<a href="' + esc(homeHref) + '" class="kbui-home">' + esc(homeLabel) + '</a>' +
            '<a href="' + esc(nav.portal) + '">◆ 全史通门户</a>' +
            '<a href="' + esc(nav.atlas) + '">🧭 纵贯线索</a>');
        box.appendChild(r3);
        // 优先落在正文容器内；无 container 时插到 footer 前（宽度由 max-width 约束）
        if (hasContainer) scope.appendChild(box);
        else {
            var footer = document.querySelector('footer');
            if (footer) footer.parentNode.insertBefore(box, footer);
            else scope.appendChild(box);
        }
    }

    function buildCrumb(nav, scope) {
        if (!nav || document.querySelector('.breadcrumb')) return;
        var c = el('div', 'kbui-crumb breadcrumb'); c.id = 'kbui-crumb';
        c.innerHTML = '<a href="' + esc(nav.siteHome) + '">网站首页</a> &gt; ' +
            '<a href="' + esc(nav.portal) + '">全史通</a> &gt; ' +
            '<a href="' + esc(nav.home) + '">' + esc(nav.periodName) + '</a> &gt; ' +
            esc(nav.topicName || nav.periodName);
        var header = scope.querySelector('.header');
        if (header) header.parentNode.insertBefore(c, header);
        else scope.insertBefore(c, scope.firstChild);
    }

    function buildDock(nav, root) {
        if (document.querySelector('.mbtn') || document.querySelector('.article-toolbar')) return; // 阅读型页已有底栏
        var dock = el('div', 'kbui-dock'); dock.id = 'kbui-dock';
        function btn(ico, label, href, disabled) {
            var b = document.createElement('button');
            b.innerHTML = '<span class="kbui-ico">' + ico + '</span><span>' + esc(label) + '</span>';
            if (disabled) b.disabled = true;
            else if (href === '#kbui-toc') b.addEventListener('click', function () {
                if (state.panel) openPanel(!state.panel.classList.contains('open'));
            });
            else if (href === '#top') b.addEventListener('click', function () {
                window.scrollTo({ top: 0, behavior: 'smooth' });
            });
            else b.addEventListener('click', function () { location.href = href; });
            return b;
        }
        dock.appendChild(btn('☰', '目录', '#kbui-toc', !state.panel));
        dock.appendChild(btn('🏠', '门户', nav ? nav.home : 'index.html', false));
        dock.appendChild(btn('←', '上一主题', nav && nav.prevTopic ? nav.prevTopic.href : '', !(nav && nav.prevTopic)));
        dock.appendChild(btn('→', '下一主题', nav && nav.nextTopic ? nav.nextTopic.href : '', !(nav && nav.nextTopic)));
        dock.appendChild(btn('↑', '顶部', '#top', false));
        root.appendChild(dock);
        state.dock = dock;
        document.body.classList.add('kbui-on');
    }

    function buildGenericNav(root, scope, hasContainer) {
        // 非时期页（atlas / 全史通门户等）：给一个统一的返回条，不做矩阵跳转
        var up = relUp(location.pathname);
        var box = el('div', 'kbui-pager'); box.id = 'kbui-pager';
        box.appendChild(el('p', 'kbui-pager-title', '🧭 返回与继续'));
        var row = el('div', 'kbui-pager-row');
        row.innerHTML =
            '<a href="' + esc(up + 'index.html') + '">🏠 知识库首页</a>' +
            '<a href="' + esc(up + 'quanshitong.html') + '">◆ 全史通门户</a>' +
            '<a href="' + esc(up + 'atlas/index.html') + '">🧭 纵贯线索</a>' +
            '<a href="' + esc(up + 'atlas/glossary.html') + '">📖 术语词典</a>';
        box.appendChild(row);
        if (hasContainer) {
            scope.appendChild(box);
        } else {
            // 门户页无 .container：插在 footer 前，避免落到版权信息之后；
            // 宽度由 .kbui-pager 的 max-width + auto 居中约束
            var footer = document.querySelector('footer');
            if (footer) footer.parentNode.insertBefore(box, footer);
            else scope.appendChild(box);
        }
    }

    function mount() {
        if (document.getElementById('kbui-root')) return { skipped: 'already mounted' };
        var container = document.querySelector('.container');
        var hasContainer = !!container;
        var scope = container || document.querySelector('main') || document.body;
        var root = el('div', 'kbui-root'); root.id = 'kbui-root';
        document.body.appendChild(root);

        var loc = parsePage(location.pathname);
        var nav = computeNav(loc);
        buildToc(root, scope);
        if (loc && loc.period) {
            buildPager(nav, scope, hasContainer);
            buildCrumb(nav, scope);
        } else {
            buildGenericNav(root, scope, hasContainer);
        }
        buildDock(nav, root);
        return { mounted: true, period: loc ? loc.period : null, topic: loc ? loc.topic : null,
            toc: state.tocItems.length, hasPager: !!document.getElementById('kbui-pager') };
    }

    api.mount = mount;
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () { try { mount(); } catch (e) {} });
    } else {
        try { mount(); } catch (e) {}
    }
    return api;
});
