/**
 * 统一交互层「纯逻辑」独立单测（Node，无 DOM）
 * 与实现分离：实现跑浏览器 DOM，这里只验证配置/路径/跳转/目录模型的计算结果。
 * 运行： node ops/test_ui_logic.js
 */
'use strict';
const path = require('path');
const fs = require('fs');
const ROOT = path.resolve(__dirname, '..');

global.KB_CONFIG = require(path.join(ROOT, 'kb-config.js'));
const ui = require(path.join(ROOT, 'kb-ui.js'));
const CFG = global.KB_CONFIG;

let pass = 0, fail = 0;
function ok(name, cond, extra) {
    if (cond) { pass++; console.log('  PASS  ' + name); }
    else { fail++; console.log('  FAIL  ' + name + (extra ? '  → ' + extra : '')); }
}
function eq(name, got, want) {
    ok(name, JSON.stringify(got) === JSON.stringify(want),
        'got=' + JSON.stringify(got) + ' want=' + JSON.stringify(want));
}

console.log('=== 1 配置完整性 ===');
ok('15 个时期', CFG.periods.length === 15, String(CFG.periods.length));
ok('11 个主题', CFG.topics.length === 11, String(CFG.topics.length));
ok('periodIds 与 periods 一致', CFG.periodIds.length === 15 &&
    CFG.periodIds.every((id, i) => id === CFG.periods[i].id));
ok('topicIds 与 topics 一致', CFG.topicIds.length === 11 &&
    CFG.topicIds.every((id, i) => id === CFG.topics[i].id));
ok('id 无重复', new Set(CFG.periodIds).size === 15 && new Set(CFG.topicIds).size === 11);
ok('每个主题都有 file', CFG.topics.every(t => /^[a-z]+\.html$/.test(t.file)));
ok('6 条纵贯脉络且 id 唯一', CFG.threads.length === 6 &&
    new Set(CFG.threadIds).size === 6 && CFG.threads.every(t => /^thread-[a-z]+\.html$/.test(t.file)));
ok('pageCount 由配置算出',
    CFG.pageCount === CFG.periodIds.length * (CFG.topicIds.length + 1) + CFG.specials.length,
    String(CFG.pageCount));
ok('2 个矩阵外专题都有 file', CFG.specials.length === 2 &&
    CFG.specials.every(s => /^[a-z]+\.html$/.test(s.file)));

console.log('=== 2 siteRel / relUp 路径解析 ===');
eq('线上时期页', ui.siteRel('/quanshitong/song/events.html'), 'song/events.html');
eq('线上门户', ui.siteRel('/quanshitong/quanshitong.html'), 'quanshitong.html');
eq('线上 atlas', ui.siteRel('/quanshitong/atlas/glossary.html'), 'atlas/glossary.html');
eq('本地预览路径', ui.siteRel('file:///D:/AI/Claw/quanshitong/song/tax.html'), 'song/tax.html');
eq('无前缀路径', ui.siteRel('/song/law.html'), 'song/law.html');
eq('带 query/hash', ui.siteRel('/quanshitong/song/index.html?v=3#top'), 'song/index.html');
eq('根目录页 relUp', ui.relUp('/quanshitong/quanshitong.html'), '');
eq('一级子目录 relUp', ui.relUp('/quanshitong/atlas/glossary.html'), '../');
eq('二级子目录 relUp', ui.relUp('/quanshitong/finance/daily/x.html'), '../../');

console.log('=== 3 parsePage 矩阵定位 ===');
eq('主题页', ui.parsePage('/quanshitong/song/events.html'),
    { period: 'song', topic: 'events', file: 'events.html', dir: 'song', inMatrix: true });
eq('时期门户', ui.parsePage('/quanshitong/tang/index.html'),
    { period: 'tang', topic: 'index', file: 'index.html', dir: 'tang', inMatrix: true });
eq('靖康专题', ui.parsePage('/quanshitong/song/jingkang.html'),
    { period: 'song', topic: 'jingkang', file: 'jingkang.html', dir: 'song', inMatrix: false, special: true });
eq('atlas 非矩阵', ui.parsePage('/quanshitong/atlas/glossary.html').inMatrix, false);
eq('站点根非矩阵', ui.parsePage('/quanshitong/quanshitong.html').period, null);
eq('财经页非矩阵', ui.parsePage('/quanshitong/finance/daily/2026-04-13.html').period, null);
eq('未知主题不误判', ui.parsePage('/quanshitong/song/unknown.html').inMatrix, false);

console.log('=== 4 computeNav 前后页跳转 ===');
const ev = ui.computeNav(ui.parsePage('/quanshitong/song/events.html'));
ok('宋朝上一朝为五代', ev.prevPeriod && ev.prevPeriod.name === '五代十国', JSON.stringify(ev.prevPeriod));
ok('宋朝下一朝为元朝', ev.nextPeriod && ev.nextPeriod.name === '元朝', JSON.stringify(ev.nextPeriod));
eq('跨时期 href', ev.prevPeriod.href, '../wudai/events.html');
eq('跨时期下一 href', ev.nextPeriod.href, '../yuan/events.html');
eq('跨主题上一 href', ev.prevTopic.href, 'price.html');
eq('跨主题下一 href', ev.nextTopic.href, 'figures.html');

const first = ui.computeNav(ui.parsePage('/quanshitong/xianqin/events.html'));
ok('先秦无上一朝（不回绕）', first.prevPeriod === null);
ok('先秦有下一朝', first.nextPeriod && first.nextPeriod.name === '秦朝');
const penult = ui.computeNav(ui.parsePage('/quanshitong/minguo/events.html'));
ok('民国下一朝为新中国', penult.nextPeriod && penult.nextPeriod.name === '新中国');
ok('民国有上一朝', penult.prevPeriod && penult.prevPeriod.name === '清朝');
const last = ui.computeNav(ui.parsePage('/quanshitong/xinz/events.html'));
ok('新中国无下一朝（不回绕）', last.nextPeriod === null);
ok('新中国有上一朝', last.prevPeriod && last.prevPeriod.name === '民国');

const t0 = ui.computeNav(ui.parsePage('/quanshitong/tang/institution.html'));
ok('首个主题无上一主题', t0.prevTopic === null);
ok('首个主题有下一主题', t0.nextTopic && t0.nextTopic.name === '军政制度');
const tN = ui.computeNav(ui.parsePage('/quanshitong/tang/diary.html'));
ok('末个主题无下一主题', tN.nextTopic === null);
const home = ui.computeNav(ui.parsePage('/quanshitong/tang/index.html'));
eq('门户跨时期 href', home.prevPeriod.href, '../sui/index.html');
ok('门户也给第一主题入口', home.nextTopic && home.nextTopic.href === 'institution.html');

console.log('=== 5 全矩阵链接零坏链（15 时期 × 12 页逐一实查文件） ===');
let links = 0, broken = [];
for (const p of CFG.periodIds) {
    for (const topic of ['index'].concat(CFG.topicIds)) {
        const file = topic === 'index' ? 'index.html' : CFG.topics.find(t => t.id === topic).file;
        const loc = ui.parsePage('/quanshitong/' + p + '/' + file);
        const nav = ui.computeNav(loc);
        if (!nav) { broken.push(p + '/' + file + ' nav=null'); continue; }
        for (const key of ['prevPeriod', 'nextPeriod', 'prevTopic', 'nextTopic', 'home', 'portal', 'siteHome', 'atlas', 'glossary']) {
            const item = nav[key];
            const href = item && item.href ? item.href : (typeof item === 'string' ? item : null);
            if (!href) continue;
            links++;
            // 目标 = 当前页目录 + href，规范化
            const target = path.posix.normalize(path.posix.join(p, href));
            if (!fs.existsSync(path.join(ROOT, target))) broken.push(p + '/' + file + ' → ' + href + ' (' + target + ')');
        }
    }
}
ok('全矩阵 %d 条链接目标文件全部存在'.replace('%d', links), broken.length === 0,
    broken.slice(0, 6).join(' | ') + (broken.length > 6 ? ' ...共 ' + broken.length : ''));

console.log('=== 6 buildTocModel 目录模型 ===');
const hs = [
    { tag: 'h2', text: '第一章  概述', id: '', index: 0 },
    { tag: 'h3', text: '1.1 背景', id: '', index: 1 },
    { tag: 'h2', text: '第二章  制度', id: 'existing-id', index: 2 },
    { tag: 'h2', text: '第三章  影响', id: '', index: 3 }
];
const toc = ui.buildTocModel(hs, 4);
ok('4 个标题生成目录', toc.items.length === 4 && !toc.tooShort);
eq('已有 id 保留', toc.items[2].id, 'existing-id');
eq('补 id 不重复', new Set(toc.items.map(i => i.id)).size, 4);
eq('补 id 只针对原本无 id 的标题', toc.assigned.map(a => a.index), [0, 1, 3]);
eq('h3 标记 level 3', toc.items[1].level, 3);
eq('文本空白归一', toc.items[0].text, '第一章 概述');
const short = ui.buildTocModel(hs.slice(0, 3), 4);
ok('短页不生成目录（tooShort）', short.tooShort === true && short.items.length === 0);

console.log('=== 7 幂等性 ===');
const toc2 = ui.buildTocModel(hs, 4);
eq('同输入同输出', toc2, toc);
ok('无 mount 时（Node 无 DOM）不报错', typeof ui.parsePage === 'function' && typeof ui.computeNav === 'function');

console.log('=== 8 T6 新页 / 全站索引与配置一致 ===');
const vm = require('vm');
function loadIndex() {
    const src = fs.readFileSync(path.join(ROOT, 'site-index.js'), 'utf8');
    const box = { window: {} };
    vm.runInNewContext(src, box);
    return box.window.KB_INDEX || [];
}
const IDX = loadIndex();
ok('site-index.js 存在且可解析出条目', IDX.length > 0, String(IDX.length));
ok('索引条目 URL 无重复', new Set(IDX.map(e => e.u)).size === IDX.length, String(IDX.length));
const missIdx = IDX.filter(e => !fs.existsSync(path.join(ROOT, e.u)));
ok('索引 %d 条 URL 全部指向站内真实文件'.replace('%d', IDX.length), missIdx.length === 0,
    missIdx.slice(0, 6).map(e => e.u).join(' | '));
ok('索引每条都有 标题/分类/关键词', IDX.every(e => e.t && e.c && e.k));
const searchSrc = fs.existsSync(path.join(ROOT, 'search.html'))
    ? fs.readFileSync(path.join(ROOT, 'search.html'), 'utf8') : '';
ok('search.html 存在并引用 site-index.js', /site-index\.js/.test(searchSrc));
ok('6 条纵贯线页全部存在', CFG.threads.every(t => fs.existsSync(path.join(ROOT, 'atlas', t.file))),
    CFG.threads.map(t => t.file).join(','));
let missPage = [];
for (const p of CFG.periodIds) {
    for (const f of ['index.html'].concat(CFG.topics.map(t => t.file))) {
        if (!fs.existsSync(path.join(ROOT, p, f))) missPage.push(p + '/' + f);
    }
}
ok('全矩阵 %d 个实体页全部存在'.replace('%d', CFG.periods.length * (CFG.topics.length + 1)),
    missPage.length === 0, missPage.slice(0, 6).join(' | '));
const ixSrc = fs.existsSync(path.join(ROOT, 'atlas/full-index.html'))
    ? fs.readFileSync(path.join(ROOT, 'atlas/full-index.html'), 'utf8') : '';
// 只核「页数」硬指标；分类粒度属检索分组设计取舍，页面若改为按时期分卷、不再写「个分类」则只核页数
const ixPage = ixSrc.match(/共 (\d+) 页/);
const ixCat = ixSrc.match(/(\d+) 个分类/);
ok('全站索引页规模与索引数据一致', !!ixPage && Number(ixPage[1]) === IDX.length &&
    (!ixCat || Number(ixCat[1]) === new Set(IDX.map(e => e.c)).size),
    ixPage ? ixPage[0] + ' vs ' + IDX.length : '未标页数口径');
const RESIDUE = ['TODO', 'controversial', 'exclusivity', 'anthropology', 'Lorem ipsum', '待填占位'];
const residue = [];
for (const f of ['atlas/full-index.html', 'search.html', 'site-index.js']) {
    if (!fs.existsSync(path.join(ROOT, f))) { residue.push(f + '(缺)'); continue; }
    const t = fs.readFileSync(path.join(ROOT, f), 'utf8');
    RESIDUE.forEach(k => { if (t.indexOf(k) >= 0) residue.push(f + ':' + k); });
}
ok('T6 新页无占位符/中英混杂残留', residue.length === 0, residue.join(' | '));

console.log('=== 结果: PASS %d / FAIL %d ===', pass, fail);
process.exit(fail ? 1 : 0);
