/**
 * kb-config.js — 全史通 · 统一配置（单一真源）
 *
 * 用途：前后页连贯跳转、目录命名、脉络清单、口径统计；
 *       全站索引 / 检索 / 生成器 / 体检脚本共用这一份数据。
 * 维护：新增时期、主题或纵贯脉络只改本文件，页面与生成器不再各自硬编码。
 * 来源：时期与主题的中文名全部取自站内现有页面文案
 *       （quanshitong.html 朝代导航、各时期 index.html 的「读《XXX》全文」卡片），
 *       未新造任何名称；时期目录均含 12 个同名 HTML，已扫描确认。
 *       THREADS 为「以史通今」新增的思想 / 信仰 / 神话纵贯脉络清单。
 * 兼容：浏览器挂 window.KB_CONFIG；Node 侧 module.exports 供 ops/ 校验脚本复用。
 */
(function (root, factory) {
    'use strict';
    var cfg = factory();
    root.KB_CONFIG = cfg;
    if (typeof module === 'object' && module.exports) module.exports = cfg;
})(typeof window !== 'undefined' ? window : globalThis, function () {
    'use strict';

    /* 时间线顺序：15 个历史时期（名称取自全史通门户「朝代导航」） */
    var PERIODS = [
        { id: 'xianqin',    name: '先秦',     icon: '🟤' },
        { id: 'qin',        name: '秦朝',     icon: '⚫' },
        { id: 'han',        name: '汉朝',     icon: '◆' },
        { id: 'sanguo',     name: '三国',     icon: '⚔️' },
        { id: 'jin',        name: '晋朝',     icon: '☕' },
        { id: 'nanbeichao', name: '南北朝',   icon: '⚔️' },
        { id: 'sui',        name: '隋朝',     icon: '🏛️' },
        { id: 'tang',       name: '唐朝',     icon: '🔴' },
        { id: 'wudai',      name: '五代十国', icon: '⚔️' },
        { id: 'song',       name: '宋朝',     icon: '🟣' },
        { id: 'yuan',       name: '元朝',     icon: '🌿' },
        { id: 'ming',       name: '明朝',     icon: '🔴' },
        { id: 'qing',       name: '清朝',     icon: '🐉' },
        { id: 'minguo',     name: '民国',     icon: '🔴' },
        { id: 'xinz',       name: '新中国',   icon: '⭐' }
    ];

    /* 主题顺序：11 个主题页（名称取自各时期门户卡片） */
    var TOPICS = [
        { id: 'institution', name: '国家机构',   file: 'institution.html' },
        { id: 'military',    name: '军政制度',   file: 'military.html' },
        { id: 'tax',         name: '税收政策',   file: 'tax.html' },
        { id: 'law',         name: '法律制度',   file: 'law.html' },
        { id: 'life',        name: '百姓生活',   file: 'life.html' },
        { id: 'class',       name: '社会阶级',   file: 'class.html' },
        { id: 'foreign',     name: '对外关系',   file: 'foreign.html' },
        { id: 'price',       name: '物价参考',   file: 'price.html' },
        { id: 'events',      name: '历史大事记', file: 'events.html' },
        { id: 'figures',     name: '关键人物',   file: 'figures.html' },
        { id: 'diary',       name: '穿越体验',   file: 'diary.html' }
    ];

    /* 不参与「时期 × 主题」矩阵、但需要被导航识别的页 */
    var SPECIALS = [
        { id: 'jingkang', name: '靖康之耻', period: 'song', file: 'jingkang.html' },
        { id: 'anshi',    name: '安史之乱', period: 'tang', file: 'anshi.html' }
    ];

    /* 思想 / 信仰 / 神话纵贯脉络：回答「今天的我们是怎么被塑造的」
     * 每条线穿过全部时期，逐站标注 继承 / 演变 / 断绝，并回链对应时期页。
     * 第 6 条是横切总表，汇总历代对教派与思想的尊崇偏向。 */
    var THREADS = [
        { id: 'myth',      name: '神话传说',   icon: '🐉', file: 'thread-myth.html',      question: '《山海经》与大禹治水怎样塑造了「天下」的想象' },
        { id: 'ru',        name: '儒家',       icon: '📜', file: 'thread-ru.html',        question: '从诸子之一到官学，再到今天的日用伦理' },
        { id: 'fa',        name: '法家',       icon: '⚖️', file: 'thread-fa.html',        question: '秦制与「以法治国」：哪些被继承、哪些被断绝' },
        { id: 'dao',       name: '道家·道教',  icon: '☯️', file: 'thread-dao.html',       question: '老庄哲学与道教信仰如何分流又合流' },
        { id: 'fo',        name: '佛家·佛教',  icon: '🪷', file: 'thread-fo.html',        question: '外来信仰如何被中国化、并进入日常生活' },
        { id: 'patronage', name: '历朝尊崇偏向', icon: '👑', file: 'thread-patronage.html', question: '历代对教派与思想的取舍总表' }
    ];

    return {
        version: '2026-12-21-1',
        siteName: '全史通',
        portal: 'quanshitong.html',
        home: 'index.html',
        atlas: 'atlas/index.html',
        glossary: 'atlas/glossary.html',
        periods: PERIODS,
        topics: TOPICS,
        specials: SPECIALS,
        threads: THREADS,
        periodIds: PERIODS.map(function (p) { return p.id; }),
        topicIds: TOPICS.map(function (t) { return t.id; }),
        threadIds: THREADS.map(function (t) { return t.id; }),
        /* 时期矩阵页数：每时期 11 主题 + 1 门户，再加矩阵外专题 */
        pageCount: PERIODS.length * (TOPICS.length + 1) + SPECIALS.length
    };
});
