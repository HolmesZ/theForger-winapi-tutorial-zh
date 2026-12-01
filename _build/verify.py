# -*- coding: utf-8 -*-
"""验收脚本：文本一致性 + 链接/资源完整性 + 残留旧标签 + 代码块完整性"""
import re, glob, os, sys, importlib.util
from bs4 import BeautifulSoup
from difflib import SequenceMatcher

spec = importlib.util.spec_from_file_location('builder', os.path.join('_build', 'build.py'))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
normalize = builder.normalize_punct

RAW, OUT = '_build/raw', 'win32-api-tutorial-zh'
norm = lambda s: re.sub(r'\s+', '', s)
# 标点归一：句号/省略号串视为等价，避免逐节点与整段规范化的实现差异造成误报
canon = lambda s: re.sub(r'[。…\.]+', '。', s)
fail = 0

print('== 1. 正文文本一致性（源文本按同一标点规则规范化后比对）==')
rewritten = []
for f in sorted(glob.glob(os.path.join(RAW, '*.html'))):
    name = os.path.basename(f)
    if os.path.exists(os.path.join('_build', 'overrides', name.replace('.html', '.txt'))):
        rewritten.append(name)
        continue
    src = BeautifulSoup(open(f, 'rb').read().decode('gb18030', errors='replace'), 'html.parser')
    m = src.find('td', class_=re.compile('SECONDARYMAIN', re.I))
    h1 = m.find('h1')
    if h1: h1.extract()
    src_code = norm(''.join(p.get_text() for p in m.find_all('pre')))
    for pre in m.find_all('pre'): pre.extract()
    a = canon(norm(normalize(m.get_text())))
    gen = BeautifulSoup(open(os.path.join(OUT, name), encoding='utf-8').read(), 'html.parser')
    body = gen.find('div', class_='article-body')
    out_code = norm(''.join(c.get_text() for c in body.select('code.language-c')))
    for x in body.select('.code-block'): x.decompose()
    b = canon(norm(body.get_text()))
    if src_code != out_code:
        fail += 1
        print('  CODE DIFF %-24s %d -> %d' % (name, len(src_code), len(out_code)))
    if a != b:
        fail += 1
        print('  DIFF %-24s %d -> %d  ratio %.5f' % (name, len(a), len(b), SequenceMatcher(None, a, b).ratio()))
        for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b).get_opcodes():
            if tag != 'equal':
                print('    ', tag, '| src:', repr(a[i1:i2])[:100], '| out:', repr(b[j1:j2])[:100])
print('  人工改写页（跳过逐字比对）: %d 页 · %s' % (len(rewritten), '、'.join(x.replace('_cn.html', '') for x in rewritten)))
print('  -> %s' % ('PASS：其余 %d 页正文一致（差异仅为标点与简繁规范化）' % (23 - len(rewritten)) if fail == 0 else '%d 页存在差异' % fail))

print('\n== 2. 资源与链接 ==')
missing, anchors_bad, ext = [], [], []
ids = {}
pages = sorted(glob.glob(os.path.join(OUT, '*.html')))
for p in pages:
    soup = BeautifulSoup(open(p, encoding='utf-8').read(), 'html.parser')
    ids[os.path.basename(p)] = {t.get('id') for t in soup.find_all(id=True)}
for p in pages:
    soup = BeautifulSoup(open(p, encoding='utf-8').read(), 'html.parser')
    base = os.path.dirname(p)
    for a in soup.find_all('a', href=True):
        h = a['href']
        if h.startswith(('http://', 'https://', 'mailto:')):
            ext.append(h); continue
        if h.startswith('#'):
            if h[1:] not in ids[os.path.basename(p)]: anchors_bad.append((os.path.basename(p), h))
            continue
        path, _, frag = h.partition('#')
        if not os.path.exists(os.path.join(base, path)):
            missing.append((os.path.basename(p), h)); continue
        if frag and os.path.basename(path) in ids and frag not in ids[os.path.basename(path)]:
            anchors_bad.append((os.path.basename(p), h))
    for img in soup.find_all('img', src=True):
        if not img['src'].startswith(('http', 'data:')) and not os.path.exists(os.path.join(base, img['src'])):
            missing.append((os.path.basename(p), img['src']))
print('  内部缺失链接/图片:', len(missing)); [print('   ', x) for x in missing[:10]]
print('  失效锚点:', len(anchors_bad)); [print('   ', x) for x in anchors_bad[:10]]
print('  外部链接:', len(ext), '| 去重域名:', sorted({re.sub(r'^https?://([^/]+).*', r'\1', u) for u in ext}))

print('\n== 3. 旧标签与编码残留 ==')
issues = []
for p in pages:
    raw = open(p, encoding='utf-8').read()
    for pat, label in [(r'<font', 'font 标签'), (r'class="[^"]*cjk', 'cjk 类'),
                       (r'charset=GB2312', 'GB2312 声明'), (r'style="margin-bottom', 'Word 样式'),
                       (r'<span[^>]*style=', '内联 span 样式'), (r'&#\d{4,};', '数字实体')]:
        n = len(re.findall(pat, raw))
        if n: issues.append((os.path.basename(p), label, n))
print('  残留问题:', len(issues)); [print('   ', x) for x in issues[:12]]

print('\n== 4. 代码块完整性 ==')
adj = 0
total = 0
for p in pages:
    body = BeautifulSoup(open(p, encoding='utf-8').read(), 'html.parser').find('div', class_='article-body')
    if not body: continue
    blocks = body.select('.code-block'); total += len(blocks)
    for x, y in zip(blocks, blocks[1:]):
        n = x.next_sibling; gap = []
        while n is not None and n is not y:
            gap.append(str(n)); n = n.next_sibling
        if not ''.join(gap).strip(): adj += 1
print('  代码块总数:', total, '| 未合并的相邻代码框:', adj)

print('\n== 5. 标点规范化统计 ==')
stat = {'全角句点．': 0, '中文句号。': 0, '中文省略号……': 0, '半角冒号': 0,
        '半角问号': 0, '半角逗号/分号/叹号': 0, '文件名点号（保留）': 0}
for p in pages:
    body = BeautifulSoup(open(p, encoding='utf-8').read(), 'html.parser').find('div', class_='article-body')
    if not body: continue
    for x in body.select('.code-block'): x.decompose()
    t = body.get_text()
    stat['全角句点．'] += t.count('．')
    stat['中文句号。'] += t.count('。')
    stat['中文省略号……'] += t.count('……')
    stat['半角冒号'] += len(re.findall(r'[\u4e00-\u9fff]:', t))
    stat['半角问号'] += len(re.findall(r'[\u4e00-\u9fff]\?', t))
    stat['半角逗号/分号/叹号'] += len(re.findall(r'[\u4e00-\u9fff][,;!]', t))
    stat['文件名点号（保留）'] += len(re.findall(r'[\u4e00-\u9fff]\.[a-z]', t))
for k, v in stat.items():
    print('  %-14s %d' % (k, v))

print('\n== 6. 规模 ==')
total_size = sum(os.path.getsize(p) for p in pages)
print('  页面 %d 个，HTML 合计 %.0f KB；assets 合计 %.0f KB'
      % (len(pages), total_size / 1024, sum(os.path.getsize(os.path.join(r, f))
        for r, _, fs in os.walk(os.path.join(OUT, 'assets')) for f in fs) / 1024))
sys.exit(1 if (fail or missing or anchors_bad or issues or adj) else 0)
