/* ============================================
   全史通 v2.0 — 全局共享交互脚本
   渐进增强：JS加载失败时所有内容可见
   ============================================ */

(function () {
    'use strict';

    // 0. 渐进增强标记
    var root = document.documentElement;
    root.classList.add('js-animate');
    document.querySelectorAll('.fade-in').forEach(function (el) {
        el.classList.remove('visible');
    });

    // 1. 阅读进度条
    var progressBar = document.getElementById('progressBar');
    if (progressBar) {
        window.addEventListener('scroll', updateProgressBar, { passive: true });
    }
    function updateProgressBar() {
        var scrollTop = document.documentElement.scrollTop || document.body.scrollTop;
        var scrollHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;
        if (scrollHeight > 0) {
            progressBar.style.width = ((scrollTop / scrollHeight) * 100) + '%';
        }
    }

    // 2. 阅读时间估算
    var readingTimeBadge = document.getElementById('readingTime');
    var mainContainer = document.querySelector('.container');
    if (readingTimeBadge && mainContainer) {
        var text = mainContainer.innerText || mainContainer.textContent || '';
        var charCount = text.replace(/\s/g, '').length;
        // 中文约400字/分钟
        var minutes = Math.ceil(charCount / 400);
        readingTimeBadge.textContent = minutes <= 1 ? '< 1 分钟' : minutes + ' 分钟阅读';
    }

    // 3. 返回顶部 & 阅读时间显示
    var backToTop = document.getElementById('backToTop');
    var scrollThreshold = 400;

    window.addEventListener('scroll', function () {
        var scrolled = window.scrollY > scrollThreshold;
        if (backToTop) {
            backToTop.classList.toggle('visible', scrolled);
        }
        if (readingTimeBadge) {
            readingTimeBadge.classList.toggle('visible', scrolled);
        }
    }, { passive: true });

    if (backToTop) {
        backToTop.addEventListener('click', function () {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }

    // 4. IntersectionObserver 滚动显示
    var fadeElements = document.querySelectorAll('.fade-in');
    if (fadeElements.length > 0 && 'IntersectionObserver' in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });

        fadeElements.forEach(function (el) { observer.observe(el); });
    } else {
        fadeElements.forEach(function (el) { el.classList.add('visible'); });
    }

    // 5. 平滑锚点滚动
    document.addEventListener('click', function (e) {
        var link = e.target.closest('a[href^="#"]');
        if (link) {
            var target = document.querySelector(link.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }
    });

    // 6. Accordion 折叠面板
    document.querySelectorAll('.accordion-header').forEach(function (header) {
        header.addEventListener('click', function () {
            var item = this.parentElement;
            var isActive = item.classList.contains('active');
            var siblings = item.parentElement.querySelectorAll('.accordion-item');
            siblings.forEach(function (sib) { sib.classList.remove('active'); });
            if (!isActive) item.classList.add('active');
        });
    });

    // 7. 导航栏滚动效果
    var nav = document.querySelector('.nav');
    if (nav) {
        window.addEventListener('scroll', function () {
            nav.classList.toggle('scrolled', window.scrollY > 30);
        }, { passive: true });
    }

    // 8. 移动端汉堡菜单
    var navToggle = document.querySelector('.nav-toggle');
    var navLinks = nav ? nav.querySelector('div') : null;
    if (navToggle && navLinks) {
        navToggle.addEventListener('click', function () {
            navLinks.classList.toggle('open');
            navToggle.textContent = navLinks.classList.contains('open') ? '\u2715' : '\u2630';
        });

        navLinks.querySelectorAll('a').forEach(function (link) {
            link.addEventListener('click', function () {
                navLinks.classList.remove('open');
                navToggle.textContent = '\u2630';
            });
        });
    }

    // 9. Tab 选项卡切换
    document.querySelectorAll('.tab-list').forEach(function (tabList) {
        tabList.querySelectorAll('.tab-btn').forEach(function (btn) {
            btn.addEventListener('click', function () {
                var targetId = this.getAttribute('data-tab');
                if (!targetId) return;
                tabList.querySelectorAll('.tab-btn').forEach(function (b) { b.classList.remove('active'); });
                this.classList.add('active');
                var tabsContainer = tabList.parentElement;
                tabsContainer.querySelectorAll('.tab-panel').forEach(function (panel) { panel.classList.remove('active'); });
                var targetPanel = document.getElementById(targetId);
                if (targetPanel) targetPanel.classList.add('active');
            });
        });
    });

    // 10. 朝代切换器
    function setDynastyExpanded(switcher, expanded) {
        var btn = switcher.querySelector('.dynasty-switcher-btn');
        if (btn) btn.setAttribute('aria-expanded', expanded ? 'true' : 'false');
    }

    /* 从 common.js 自身的 src 推导站点内相对前缀：根页 ''，子目录页 '../' */
    function sharedResourcePrefix() {
        var scripts = document.getElementsByTagName('script');
        for (var i = scripts.length - 1; i >= 0; i--) {
            var src = scripts[i].getAttribute('src') || '';
            var pos = src.lastIndexOf('common.js');
            if (pos >= 0) return src.slice(0, pos);
        }
        var p = String(location.pathname || '').replace(/\\/g, '/');
        var idx = p.indexOf('/quanshitong/');
        var rel = idx >= 0 ? p.slice(idx + '/quanshitong/'.length) : p.replace(/^\/+/, '');
        var depth = Math.max(0, rel.split('/').length - 1);
        return depth > 0 ? new Array(depth + 1).join('../') : '';
    }

    /* 与 kb-config.js 的 PERIODS 同源（ops/kb_check.py 会校验两者一致）。
       旧朝代页下拉只有 13 条，曾补「先秦」；第 15 时期「新中国」上线后改为按时间线
       幂等补齐任意缺失时期，避免逐页复制粘贴。config 加载完成后会再校准一次。 */
    var FALLBACK_PERIODS = [
        ['xianqin', '先秦（源头）'], ['qin', '秦朝'], ['han', '汉朝'], ['sanguo', '三国'],
        ['jin', '晋朝'], ['nanbeichao', '南北朝'], ['sui', '隋朝'], ['tang', '唐朝'],
        ['wudai', '五代十国'], ['song', '宋朝'], ['yuan', '元朝'], ['ming', '明朝'],
        ['qing', '清朝'], ['minguo', '民国'], ['xinz', '新中国']
    ];

    function ensureDynastyLinks(periods) {
        var prefix = sharedResourcePrefix();
        document.querySelectorAll('.dynasty-dropdown').forEach(function (dd) {
            var links = Array.prototype.slice.call(dd.querySelectorAll('a'));
            function find(id) {
                return links.filter(function (a) {
                    return (a.getAttribute('href') || '').indexOf(id + '/index.html') >= 0;
                })[0] || null;
            }
            /* 从后往前插，锚点取「其后第一个已存在的时期」，保证时间线顺序正确 */
            for (var i = periods.length - 1; i >= 0; i--) {
                var id = periods[i][0];
                if (find(id)) continue;
                var a = document.createElement('a');
                a.setAttribute('href', prefix + id + '/index.html');
                a.textContent = periods[i][1];
                var anchor = null;
                for (var j = i + 1; j < periods.length; j++) {
                    anchor = find(periods[j][0]);
                    if (anchor) break;
                }
                dd.insertBefore(a, anchor);
                links = Array.prototype.slice.call(dd.querySelectorAll('a'));
            }
            dd.setAttribute('data-kbui-preqin', 'done');
        });
    }

    ensureDynastyLinks(FALLBACK_PERIODS);
    /* config 异步加载完成后用真源再校准一次，双保险 */
    window.__KB_DYNASTY_SYNC__ = function (cfg) {
        if (!cfg || !cfg.periods) return;
        ensureDynastyLinks(cfg.periods.map(function (p) {
            return [p.id, p.id === 'xianqin' ? '先秦（源头）' : p.name];
        }));
    };

    document.querySelectorAll('.dynasty-switcher').forEach(function (switcher) {
        var btn = switcher.querySelector('.dynasty-switcher-btn');
        if (btn) {
            btn.setAttribute('aria-haspopup', 'true');
            btn.setAttribute('aria-expanded', 'false');
            btn.addEventListener('click', function (e) {
                e.stopPropagation();
                document.querySelectorAll('.dynasty-switcher').forEach(function (s) {
                    if (s !== switcher) {
                        s.classList.remove('open');
                        setDynastyExpanded(s, false);
                    }
                });
                switcher.classList.toggle('open');
                setDynastyExpanded(switcher, switcher.classList.contains('open'));
            });
            document.addEventListener('click', function (e) {
                if (!switcher.contains(e.target)) {
                    switcher.classList.remove('open');
                    setDynastyExpanded(switcher, false);
                }
            });
        }
    });

    // 11. 主题切换（暗/亮）
    var themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        // 读取保存的主题
        var savedTheme = localStorage.getItem('qst-theme');
        if (savedTheme) {
            root.setAttribute('data-theme', savedTheme);
            themeToggle.textContent = savedTheme === 'light' ? '\u263E' : '\u263D';
        }

        themeToggle.addEventListener('click', function () {
            var current = root.getAttribute('data-theme');
            var next = current === 'light' ? 'dark' : 'light';
            root.setAttribute('data-theme', next);
            themeToggle.textContent = next === 'light' ? '\u263E' : '\u263D';
            localStorage.setItem('qst-theme', next);
        });
    }

    // 12. 已可见元素立即激活
    setTimeout(function () {
        document.querySelectorAll('.fade-in:not(.visible)').forEach(function (el) {
            var rect = el.getBoundingClientRect();
            if (rect.top < window.innerHeight) {
                el.classList.add('visible');
            }
        });
    }, 60);

    // 13. 朝代页面导航增强
    if (nav) {
        var logoLink = nav.querySelector('a.logo');
        if (logoLink) {
            var logoHref = logoLink.getAttribute('href');
            if (logoHref && logoHref === '../index.html') {
                logoLink.setAttribute('href', '../quanshitong.html');
                var portalLink = document.createElement('a');
                portalLink.setAttribute('href', '../index.html');
                portalLink.textContent = '\uD83C\uDFE0';
                portalLink.style.cssText = 'font-size:0.9em;margin-right:4px;';
                logoLink.parentNode.insertBefore(portalLink, logoLink.nextSibling);
            }
        }
    }

    // 14. 键盘快捷键（可选增强）
    document.addEventListener('keydown', function (e) {
        // Escape 关闭所有下拉
        if (e.key === 'Escape') {
            document.querySelectorAll('.dynasty-switcher.open').forEach(function (s) {
                s.classList.remove('open');
                setDynastyExpanded(s, false);
            });
            if (navLinks) navLinks.classList.remove('open');
            if (navToggle) navToggle.textContent = '\u2630';
        }
        // T 键切换主题
        if (e.key === 't' && !e.ctrlKey && !e.metaKey && !e.altKey && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
            if (themeToggle) themeToggle.click();
        }
    });

    // 15. 首页滚动提示点击
    var scrollHint = document.querySelector('.scroll-hint');
    if (scrollHint) {
        scrollHint.addEventListener('click', function () {
            var intro = document.getElementById('intro');
            if (intro) {
                intro.scrollIntoView({ behavior: 'smooth' });
            } else {
                window.scrollBy({ top: window.innerHeight * 0.6, behavior: 'smooth' });
            }
        });
    }

})();

/* ============================================================
   统一交互层引导器（kb-ui）
   - 只在本文件挂一处，174 个引用 common.js 的页面零改动自动获得新交互
   - 渐进增强：加载失败或脚本报错，正文照常可读
   - 幂等：window.__KBUI_BOOTED__ 保证只加载一次
   - 按当前 script 的 src 自动计算资源根目录，兼容根目录页与子目录页
   ============================================================ */
(function () {
    'use strict';
    if (window.__KBUI_BOOTED__) return;
    window.__KBUI_BOOTED__ = true;

    /* 作用域：'pilot' = 仅样板页；'all' = 全部引用 common.js 的页面。
       由 ops/ui_scope.py 切换，样板验收通过后才铺开。 */
    var KB_UI_SCOPE = 'all';
    var KB_UI_PILOT = [
        'quanshitong.html',
        'xianqin/index.html', 'qin/index.html', 'han/index.html', 'sanguo/index.html',
        'jin/index.html', 'nanbeichao/index.html', 'sui/index.html', 'tang/index.html',
        'wudai/index.html', 'song/index.html', 'yuan/index.html', 'ming/index.html',
        'qing/index.html', 'minguo/index.html', 'xinz/index.html',
        'atlas/index.html', 'atlas/glossary.html', 'atlas/deep-topics.html',
        'atlas/roadmap.html', 'atlas/tax-line.html',
        'song/jingkang.html', 'song/events.html'
    ];

    try {
        var path = location.pathname.replace(/\\/g, '/');
        var m = path.match(/(?:^|\/)quanshitong\/(.*)$/);
        var rel = (m ? m[1] : path.replace(/^\/+/, '')).split('?')[0].split('#')[0];
        if (KB_UI_SCOPE === 'pilot' && KB_UI_PILOT.indexOf(rel) < 0) return;

        /* 资源根目录：与 common.js 同目录 */
        var base = '';
        var scripts = document.getElementsByTagName('script');
        for (var i = 0; i < scripts.length; i++) {
            var src = scripts[i].getAttribute('src') || '';
            if (/(^|\/)common\.js(\?|$)/.test(src)) {
                base = src.replace(/common\.js.*$/, '');
                break;
            }
        }

        var link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = base + 'kb-ui.css';
        document.head.appendChild(link);

        /* 顺序加载：config 必须先于 ui */
        function load(file, done) {
            var s = document.createElement('script');
            s.src = base + file;
            s.onload = done;
            s.onerror = function () { /* 静默：正文不受影响 */ };
            document.head.appendChild(s);
        }
        load('kb-config.js', function () {
            if (window.__KB_DYNASTY_SYNC__) window.__KB_DYNASTY_SYNC__(window.KB_CONFIG);
            load('kb-ui.js', function () {});
        });
    } catch (e) {
        /* 渐进增强：任何异常都不影响原有 15 项交互与正文 */
    }
})();
