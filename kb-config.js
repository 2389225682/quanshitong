/**
 * kb-config.js — 全史通 · 统一配置（单一真源）
 *
 * 用途：前后页连贯跳转、目录命名；后续全站索引 / 检索 / 生成器共用这一份数据。
 * 维护：新增时期或主题只改本文件，页面与生成器不再各自硬编码。
 * 来源：时期与主题的中文名全部取自站内现有页面文案
 *       （quanshitong.html 朝代导航、各时期 index.html 的「读《XXX》全文」卡片），
 *       未新造任何名称；14 个时期目录均含 12 个同名 HTML，已扫描确认。
 * 兼容：浏览器挂 window.KB_CONFIG；Node 侧 module.exports 供 ops/ 校验脚本复用。
 */
(function (root, factory) {
    'use strict';
    var cfg = factory();
    root.KB_CONFIG = cfg;
    if (typeof module === 'object' && module.exports) module.exports = cfg;
})(typeof window !== 'undefined' ? window : globalThis, function () {
    'use strict';

    /* 时间线顺序：14 个历史时期（名称取自全史通门户「朝代导航」） */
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
        { id: 'minguo',     name: '民国',     icon: '🔴' }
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
        { id: 'jingkang', name: '靖康之耻', period: 'song', file: 'jingkang.html' }
    ];

    return {
        version: '2026-12-10',
        siteName: '全史通',
        portal: 'quanshitong.html',
        home: 'index.html',
        atlas: 'atlas/index.html',
        glossary: 'atlas/glossary.html',
        periods: PERIODS,
        topics: TOPICS,
        specials: SPECIALS,
        periodIds: PERIODS.map(function (p) { return p.id; }),
        topicIds: TOPICS.map(function (t) { return t.id; })
    };
});
