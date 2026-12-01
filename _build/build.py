# -*- coding: utf-8 -*-
"""
构建脚本：将 winprog.org 简体中文教程（GB2312 旧式表格布局）
重建为现代静态站点：语义化结构 + 亮/暗主题 + Prism 高亮 + 全文搜索 + 首页。
"""
import os
import re
import sys
import json
import html as htmlmod
from bs4 import BeautifulSoup, NavigableString, Tag

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)
import copyedit as ce  # noqa: E402
RAW = os.path.join(BASE, 'raw')
OUT = os.path.abspath(os.path.join(BASE, '..', 'win32-tutorial-theForger-zh'))

# 部署到 GitHub Pages 后，把这里改成实际地址（末尾带斜杠），
# 例如 "https://<用户名>.github.io/win32-api-tutorial-zh/"，
# 重新构建即可生成 canonical、sitemap.xml 与 robots.txt。
SITE_URL = 'https://holmesz.github.io/win32-tutorial-theForger-zh/'

SITE_NAME = "theForger's Win32 API 教程（简体中文）"
SITE_DESC = ('theForger\'s Win32 API 教程简体中文版：用 C 语言从零编写 Windows 桌面程序，'
             '23 章完整内容，排版优化与译文润色，支持代码高亮、亮暗主题与全文搜索。')

CHAPTERS = [
    ("start_cn.html",            "开始学习",                "基础"),
    ("simple_window_cn.html",    "一个简单的窗口",            "基础"),
    ("handle_msg_cn.html",       "处理消息",                "基础"),
    ("message_loop_cn.html",     "理解消息循环",              "基础"),
    ("resources_cn.html",        "使用资源",                "基础"),
    ("menus_cn.html",            "菜单和图标",              "基础"),
    ("dialogs_cn.html",          "对话框",                  "基础"),
    ("modeless_dialogs_cn.html", "非模态对话框",             "基础"),
    ("controls_cn.html",         "标准控件",                "基础"),
    ("dlgfaq_cn.html",           "对话框常见问题",            "基础"),
    ("app_one_cn.html",          "在运行时创建控件",           "创建一个简单应用"),
    ("app_two_cn.html",          "文件与常用对话框",           "创建一个简单应用"),
    ("app_three_cn.html",        "工具栏与状态栏",            "创建一个简单应用"),
    ("app_four_cn.html",         "多文档界面",              "创建一个简单应用"),
    ("bitmaps_cn.html",          "位图，设备上下文",           "图形设备接口"),
    ("transparency_cn.html",     "透明位图",                "图形设备接口"),
    ("animation_cn.html",        "定时器与动画",             "图形设备接口"),
    ("fonts_cn.html",            "文本、字体与颜色",           "图形设备接口"),
    ("references_cn.html",       "参考",                   "工具与文档"),
    ("msvc_cn.html",             "免费的 Visual C++",       "工具与文档"),
    ("errors_cn.html",           "常见错误的解決方法",          "附表"),
    ("apivsmfc_cn.html",         "API vs. MFC",           "附表"),
    ("resnotes_cn.html",         "关于资源文件的说明",          "附表"),
]

GROUP_DESC = {
    "基础": "从最简单的 Win32 程序开始，依次讲清窗口、消息、资源、菜单与对话框。",
    "创建一个简单应用": "四步搭建一个可用的多文档编辑器：控件、文件对话框、工具栏、MDI。",
    "图形设备接口": "GDI 绘图基础：设备上下文、位图与透明、定时器动画、字体与文字。",
    "工具与文档": "参考书目、编译器与工具链说明。",
    "附表": "常见错误速查、API 与 MFC 的取舍、资源文件细节。",
}


def normalize_punct(text):
    """整段规范化（校验脚本复用）。"""
    t = ce.norm_punct(text, '', '')
    t = re.sub(r'。\s*。', '。', t)
    t = t.replace('……。', '……').replace('。。', '。').replace('，。', '。')
    return ce.to_hans(t)


esc = lambda s: htmlmod.escape(s, quote=False)
esc_attr = lambda s: htmlmod.escape(s, quote=True)

BLOCK_TAGS = {'p', 'pre', 'h1', 'h2', 'h3', 'h4', 'h5', 'ul', 'ol', 'dl',
              'table', 'div', 'blockquote', 'hr', 'center'}

IMG_ALT = {'button_close.gif': '关闭按钮'}


def map_href(href):
    if not href:
        return None
    href = href.strip()
    if href.startswith('images/'):
        return 'assets/img/' + href[len('images/'):]
    if href in ('#free_borland_command_line',):
        return None
    if href.startswith('http://winprog.org/tutorial/errors.html'):
        frag = href.split('#', 1)[1] if '#' in href else ''
        return 'errors_cn.html' + ('#' + frag if frag else '')
    if href.startswith('http://winprog.org/tutorial'):
        return 'index.html'
    if re.match(r'^[A-Za-z0-9_\-]+\.html(#.*)?$', href):
        return href
    return href


class _Ctx:
    """记录整段纯文本、游标与行内代码词表。"""
    __slots__ = ('text', 'pos', 'ident_re')

    def __init__(self, text, ident_re=None):
        self.text = text
        self.pos = 0
        self.ident_re = ident_re


def inline(node, ctx=None):
    if ctx is None:
        ctx = _Ctx(node.get_text() if isinstance(node, Tag) else '', IDENT_RE)
    out = []
    for c in node.children:
        if isinstance(c, NavigableString):
            raw = str(c)
            start = ctx.pos
            ctx.pos += len(raw)
            prev = ctx.text[start - 1] if start > 0 else ''
            nxt = ctx.text[start + len(raw)] if start + len(raw) < len(ctx.text) else ''
            out.append(ce.render_text(raw, prev, nxt, ctx.ident_re))
            continue
        n = c.name
        if n in ('font', 'span', 'small', 'big', 'tt', 'o:p'):
            out.append(inline(c, ctx))
        elif n in ('b', 'strong'):
            out.append('<strong>' + inline(c, ctx) + '</strong>')
        elif n in ('i', 'em'):
            out.append('<em>' + inline(c, ctx) + '</em>')
        elif n == 'u':
            out.append('<u>' + inline(c, ctx) + '</u>')
        elif n == 'br':
            out.append('<br>')
        elif n == 'code':
            out.append('<code>' + esc(c.get_text()) + '</code>')
        elif n == 'a':
            href = map_href(c.get('href'))
            txt = inline(c, ctx)
            aid = c.get('name') or (c.get('id') if not c.get('href') else None)
            if aid:
                txt = '<span id="%s"></span>%s' % (esc_attr(aid), txt)
            if not href:
                out.append(txt)
            elif href.startswith('http'):
                out.append('<a href="%s" class="external" target="_blank" rel="noopener noreferrer">%s</a>'
                           % (esc_attr(href), txt))
            else:
                out.append('<a href="%s">%s</a>' % (esc_attr(href), txt))
        elif n == 'img':
            src = map_href(c.get('src') or '')
            name = os.path.basename(src or '')
            alt = IMG_ALT.get(name, '界面示意图')
            align = (c.get('align') or '').lower()
            cls = 'inline-img'
            if align in ('right', 'left'):
                cls += ' float-' + align
            out.append('<img class="%s" src="%s" alt="%s">' % (cls, esc_attr(src), esc_attr(alt)))
        else:
            out.append(inline(c))
    frag = ''.join(out)
    # 收尾：清理拆到多个标签里的重复标点（如「。”</strong>。”」「.</font>。」）
    frag = re.sub(r'(?<=[\u4e00-\u9fff])\.{2,}', '……', frag)
    frag = re.sub(r'\.(?=。)|(?<=。)\.', '', frag)
    frag = frag.replace('……。', '……').replace('。。', '。').replace('，。', '。')
    return frag


def plain(text_html):
    return re.sub(r'<[^>]+>', '', text_html).replace('\u3000', '').strip()


def is_pseudo_heading(p):
    txt = p.get_text().strip()
    if not txt or len(txt) > 40:
        return None
    fonts = p.find_all('font')
    if len(fonts) == 1 and fonts[0].get('size') in ('4', '5'):
        if fonts[0].get_text().strip() == txt:
            return txt
    return None


def sole_image(node):
    imgs = node.find_all('img')
    if len(imgs) != 1:
        return None
    if plain(node.get_text()):
        return None
    others = [t for t in node.find_all(True)
              if t.name not in ('img', 'font', 'span', 'br', 'p')]
    return imgs[0] if not others else None


def render_code(text, lang='c'):
    code = text.replace('\r\n', '\n').strip('\n')
    label = {'c': 'C', 'rc': 'RC', 'h': 'H'}.get(lang, lang.upper() or 'C')
    cls = ' class="language-c"' if lang == 'c' else ''
    return ('<div class="code-block"><div class="code-head">'
            '<span class="code-lang">%s</span>'
            '<button type="button" class="copy-btn" data-copy>复制</button>'
            '</div><pre class="code"><code%s>%s</code></pre></div>'
            % (label, cls, esc(code)))


def render_figure(tag, hero=False):
    src = map_href(tag.get('src') or '')
    if not src:
        return ''
    cls = 'figure figure-hero' if hero else 'figure'
    return ('<figure class="%s"><img src="%s" alt="示意图" loading="lazy"></figure>'
            % (cls, esc_attr(src)))


def walk(node, out, state):
    for c in node.children:
        if isinstance(c, NavigableString):
            t = str(c)
            if plain(esc(t)):
                out.append('<p>' + ce.render_text(t.strip(), '', '', IDENT_RE) + '</p>')
            continue
        n = c.name
        if n in ('font', 'span', 'center', 'div', 'small', 'big'):
            if any(isinstance(x, Tag) and x.name in BLOCK_TAGS for x in c.find_all(recursive=False)):
                walk(c, out, state)
            else:
                img = sole_image(c)
                if img is not None:
                    out.append(render_figure(img))
                    continue
                frag = inline(c).strip()
                if frag and (plain(frag) or '<img' in frag):
                    out.append('<p>' + frag + '</p>')
                    state['text'] += ' ' + plain(frag)
            continue
        if n == 'p':
            # Word 导出的页面里 <p> 常把 <h3>/<pre>/<p> 套在里面，此时按容器处理
            if any(isinstance(x, Tag) and x.name in BLOCK_TAGS for x in c.find_all(recursive=False)):
                walk(c, out, state)
                continue
            cls = ' '.join(c.get('class') or []).upper()
            if 'NOTE' in cls:
                frag = inline(c).strip()
                if frag:
                    out.append('<aside class="note">' + frag + '</aside>')
                    state['text'] += ' ' + plain(frag)
                continue
            img = sole_image(c)
            if img is not None:
                out.append(render_figure(img))
                continue
            ph = is_pseudo_heading(c)
            if ph:
                state['hid'] += 1
                out.append('<h3 id="s%d">%s</h3>' % (state['hid'], ce.render_text(ph, '', '', IDENT_RE)))
                continue
            frag = inline(c).strip()
            if frag and (plain(frag) or '<img' in frag):
                out.append('<p>' + frag + '</p>')
                state['text'] += ' ' + plain(frag)
            continue
        if n == 'h1':
            for img in c.find_all('img'):
                state['hero'].append(img)
            state['title'] = normalize_punct(c.get_text().strip())
            continue
        if n in ('h2', 'h3', 'h4'):
            frag = inline(c).strip()
            if plain(frag):
                state['hid'] += 1
                lvl = 2
                out.append('<h%d id="s%d">%s</h%d>' % (lvl, state['hid'], frag, lvl))
                state['outline'].append(('s%d' % state['hid'], plain(frag)))
                state['text'] += ' ' + plain(frag)
            continue
        if n == 'pre':
            # 以元组暂存，稍后合并被拆开的相邻代码块
            out.append(('code', c.get_text()))
            continue
        if n in ('ul', 'ol'):
            items = []
            for li in c.find_all('li', recursive=False):
                frag = inline(li).strip()
                if frag:
                    items.append('<li>' + frag + '</li>')
                    state['text'] += ' ' + plain(frag)
            if items:
                out.append('<%s class="list">%s</%s>' % (n, ''.join(items), n))
            continue
        if n == 'dl':
            walk(c, out, state)
            continue
        if n == 'img':
            fig = render_figure(c)
            if fig:
                out.append(fig)
            continue
        if n == 'hr':
            continue
        if n == 'a':
            frag = inline(c).strip()
            if plain(frag):
                out.append('<p>' + frag + '</p>')
            continue
        if n == 'table':
            walk(c, out, state)
            continue
        walk(c, out, state)


IDENT_RE = ce.build_ident_re(set(ce.TYPE_WORDS))


OVERRIDE_DIR = os.path.join(BASE, 'overrides')


def parse_override(text):
    """解析人工改写稿：## 小节标题 / 段落 / - 列表 / ``` 代码块 / **粗体**。"""
    blocks = []
    lines = text.split('\n')
    i, n = 0, len(lines)
    while i < n:
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith('## '):
            blocks.append(('h2', line[3:].strip()))
            i += 1
            continue
        if line.startswith('### '):
            blocks.append(('h3', line[4:].strip()))
            i += 1
            continue
        if line.startswith('```'):
            lang = line[3:].strip().lower() or 'c'
            i += 1
            code = []
            while i < n and not lines[i].startswith('```'):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append(('code', '\n'.join(code), lang))
            continue
        m_img = re.match(r'^!\[(.*?)\]\((.+?)\)\s*$', line)
        if m_img:
            blocks.append(('img', m_img.group(1), m_img.group(2)))
            i += 1
            continue
        if line.startswith('- '):
            items = []
            while i < n and lines[i].startswith('- '):
                items.append(lines[i][2:].strip())
                i += 1
            blocks.append(('ul', items))
            continue
        para = [line.strip()]
        i += 1
        while i < n and lines[i].strip() and not lines[i].startswith(('## ', '### ', '```', '- ')):
            para.append(lines[i].strip())
            i += 1
        blocks.append(('p', ''.join(para)))
    return blocks


def render_override(blocks, state):
    codes = [b[1] for b in blocks if b[0] == 'code']
    global IDENT_RE
    IDENT_RE = ce.build_ident_re(ce.collect_vocab(codes))
    out, hid, outline = [], 0, []
    for item in blocks:
        kind, val = item[0], item[1]
        if kind == 'code':
            out.append(render_code(val, item[2]))
        elif kind == 'img':
            out.append('<figure class="figure"><img src="assets/img/%s" alt="%s" loading="lazy"></figure>'
                       % (esc_attr(item[2]), esc_attr(val)))
        elif kind in ('h2', 'h3'):
            hid += 1
            out.append('<h2 id="s%d">%s</h2>' % (hid, ce.render_text(val, '', '', None)))
            outline.append(('s%d' % hid, val))
        elif kind == 'ul':
            out.append('<ul class="list">' + ''.join('<li>%s</li>' % inline_text(x) for x in val) + '</ul>')
        else:
            out.append('<p>' + inline_text(val) + '</p>')
    return '\n'.join(out), codes, outline


def inline_text(text):
    """把 `反引号` 行内代码与 **粗体** 转成 HTML，其余按词表自动标注。"""
    out = []
    for part in re.split(r'(`[^`]+`|\*\*.+?\*\*)', text):
        if not part:
            continue
        if len(part) > 2 and part.startswith('`') and part.endswith('`'):
            out.append('<code>%s</code>' % esc(part[1:-1]))
        elif part.startswith('**') and part.endswith('**'):
            out.append('<strong>' + ce.render_text(part[2:-2], '', '', IDENT_RE) + '</strong>')
        else:
            out.append(ce.render_text(part, '', '', IDENT_RE))
    return ''.join(out)


def transform(fname):
    ov = os.path.join(OVERRIDE_DIR, fname.replace('.html', '.txt'))
    if os.path.exists(ov):
        blocks = parse_override(open(ov, encoding='utf-8').read())
        state = {'hid': 0, 'text': '', 'code': [], 'hero': [], 'title': '', 'promote': True}
        body, codes, outline = render_override(blocks, state)
        hero = ''
        raw = open(os.path.join(RAW, fname), 'rb').read()
        soup = BeautifulSoup(raw.decode('gb18030', errors='replace'), 'html.parser')
        main = soup.find('td', class_=re.compile('SECONDARYMAIN', re.I))
        h1 = main.find('h1') if main else None
        title = ce.to_hans(h1.get_text().strip()) if h1 else ''
        title = ce.space_cjk_latin(title)
        if h1:
            for img in h1.find_all('img'):
                hero += render_figure(img, hero=True)
        plain_text = main.get_text()
        return {'title': title, 'body': body, 'hero': hero,
                'text': plain_text, 'codes': codes, 'outline': outline}

    raw = open(os.path.join(RAW, fname), 'rb').read()
    doc = raw.decode('gb18030', errors='replace')
    soup = BeautifulSoup(doc, 'html.parser')
    main = soup.find('td', class_=re.compile('SECONDARYMAIN', re.I))
    if main is None:
        raise RuntimeError('no main: ' + fname)
    state = {'hid': 0, 'text': '', 'code': [], 'hero': [], 'title': '',
             'promote': len(main.find_all('h2')) == 0, 'outline': []}
    codes_in = [p.get_text() for p in main.find_all('pre')]
    global IDENT_RE
    IDENT_RE = ce.build_ident_re(ce.collect_vocab(codes_in))

    out = []
    walk(main, out, state)

    # 合并相邻代码块：原文常把一个片段拆成多个 <pre>，中间只有空白
    merged = []
    for item in out:
        if isinstance(item, tuple):
            if merged and isinstance(merged[-1], tuple):
                merged[-1] = ('code', merged[-1][1].rstrip('\n') + '\n' + item[1].lstrip('\n'))
            else:
                merged.append(item)
        else:
            merged.append(item)

    codes = [i[1] for i in merged if isinstance(i, tuple)]
    body = '\n'.join(render_code(x[1]) if isinstance(x, tuple) else x for x in merged)
    body = re.sub(r'(?:<p>\s*</p>\s*)+', '', body)
    hero = ''.join(render_figure(i, hero=True) for i in state['hero'])
    return {'title': state['title'], 'body': body, 'hero': hero,
            'text': state['text'], 'codes': codes, 'outline': state['outline']}


THEME_BOOT = ("<script>(function(){try{var s=localStorage.getItem('wp-theme');"
              "var d=window.matchMedia('(prefers-color-scheme: dark)').matches;"
              "document.documentElement.setAttribute('data-theme',s||(d?'dark':'light'));}"
              "catch(e){document.documentElement.setAttribute('data-theme','light');}})();</script>")

TOPBAR = """<header class="topbar">
  {toggle}
  <a class="brand" href="index.html">
    <span class="brand-mark" aria-hidden="true">W</span>
    <span class="brand-text"><strong>theForger's Win32 API 教程</strong><small>简体中文 · 第二版</small></span>
  </a>
  <div class="topbar-actions">
    <button type="button" class="search-trigger" id="searchOpen" aria-label="搜索全文">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M16.5 16.5 21 21"/></svg>
      <span>搜索</span><kbd>/</kbd>
    </button>
    <button type="button" class="icon-btn theme-toggle" id="themeToggle" aria-label="切换亮色 / 暗色主题" title="切换亮色 / 暗色主题">
      <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.2 5.2l1.9 1.9M16.9 16.9l1.9 1.9M18.8 5.2l-1.9 1.9M7.1 16.9l-1.9 1.9"/></svg>
      <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.2A8.2 8.2 0 1 1 9.8 4a6.6 6.6 0 0 0 10.2 10.2Z"/></svg>
    </button>
  </div>
</header>"""

NAV_TOGGLE = """<button type="button" class="icon-btn nav-toggle" id="navToggle" aria-label="打开目录" aria-expanded="false" aria-controls="sidebar">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
  </button>"""

SEARCH_MODAL = """<div class="search-modal" id="searchModal" role="dialog" aria-modal="true" aria-labelledby="searchLabel" hidden>
  <div class="search-panel">
    <div class="search-bar">
      <svg class="search-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M16.5 16.5 21 21"/></svg>
      <label class="visually-hidden" for="searchInput" id="searchLabel">搜索教程全文</label>
      <input id="searchInput" type="search" placeholder="搜索章节、API 名称或关键词…" autocomplete="off" spellcheck="false">
      <button type="button" class="search-close" id="searchClose" aria-label="关闭搜索">Esc</button>
    </div>
    <div class="search-hint" id="searchHint">输入关键词，支持中文与 API 名称；上下键选择，回车跳转。</div>
    <ul class="search-results" id="searchResults" role="listbox" aria-label="搜索结果"></ul>
  </div>
</div>"""

SCRIPTS = """<script src="assets/js/prism-core.min.js"></script>
<script src="assets/js/prism-c.min.js"></script>
<script src="assets/js/search-index.js"></script>
<script src="assets/js/app.js"></script>"""

SIDEBAR = """<aside class="sidebar" id="sidebar" aria-label="章节目录">
    <div class="sidebar-head"><span>目录</span><span class="sidebar-count">共 23 章</span></div>
    <nav class="toc">
      <a class="toc-home{home_cls}" href="index.html">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10.5 12 4l8 6.5V20a1 1 0 0 1-1 1h-4.5v-6h-5v6H5a1 1 0 0 1-1-1z"/></svg>
        教程首页</a>
{nav}
    </nav>
    <div class="sidebar-foot">
      <a href="downloads/source.zip" class="sidebar-link" download>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 10l5 5 5-5M5 20h14"/></svg>
        示例源码（zip）</a>
      <a href="https://winprog.org/tutorial/" class="sidebar-link external" target="_blank" rel="noopener noreferrer">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14 0 18M12 3c-3 3.5-3 14 0 18"/></svg>
        原文站点</a>
    </div>
  </aside>"""


def sidebar_html(active_file):
    home_cls = ' is-active' if active_file is None else ''
    return SIDEBAR.format(home_cls=home_cls, nav=nav_html(active_file))


PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · theForger's Win32 API 教程（简体中文）</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="{keywords}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<meta name="author" content="Brooks Miles（theForger） / 湛宗儒">
<meta property="og:type" content="article">
<meta property="og:site_name" content="theForger's Win32 API 教程（简体中文）">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="twitter:card" content="summary">
{canonical}<script type="application/ld+json">{jsonld}</script>
<link rel="stylesheet" href="assets/css/site.css">
{theme_boot}
</head>
<body>
<a class="skip-link" href="#content">跳到正文</a>
{topbar}

<div class="shell">
  {sidebar}
  <div class="backdrop" id="backdrop" hidden></div>

  <main class="main" id="content">
    <article class="article">
      <header class="article-head">
        <p class="crumbs"><a href="index.html">教程</a><span class="sep">/</span><span>{group}</span></p>
        <h1>{h1}</h1>
        <p class="article-meta">第 {no} 章 · 共 23 章<span class="dot">·</span>约 {words} 字</p>
      </header>
      {hero}
      <div class="article-body">
{body}
      </div>
      <footer class="article-foot">
{pager}
        <p class="foot-note">原文：theForger's Win32 API Tutorial（原作者 Brooks Miles）· 简体中文译本：湛宗儒<br>本站为排版优化与翻译润色版本，非官方发布 · Copyright © 1998-2008, Brook Miles. All rights reserved.</p>
      </footer>
    </article>
  </main>
</div>

{pagetoc}
{search}
{scripts}
</body>
</html>
"""

HOME = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>theForger's Win32 API 教程（简体中文）· 排版优化与翻译润色版</title>
<meta name="description" content="theForger's Win32 API 教程简体中文译本的排版优化与翻译润色版：无衬线字体、代码语法高亮、可收起的两级目录、亮暗主题与全文搜索，译文经自然中文润色。">
<meta name="keywords" content="Win32 API,Windows 编程,C 语言,Win32 教程,API 入门,桌面开发,theForger">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<meta name="author" content="Brooks Miles（theForger） / 湛宗儒">
<meta property="og:type" content="website">
<meta property="og:site_name" content="theForger's Win32 API 教程（简体中文）">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="theForger's Win32 API 教程（简体中文）· 排版优化与翻译润色版">
<meta property="og:description" content="用 C 语言从零编写 Windows 桌面程序：23 章完整教程，排版优化与译文润色，支持代码高亮、亮暗主题与全文搜索。">
<meta name="twitter:card" content="summary">
{canonical}<script type="application/ld+json">{homejsonld}</script>
<link rel="stylesheet" href="assets/css/site.css">
{theme_boot}
</head>
<body>
<a class="skip-link" href="#content">跳到正文</a>
{topbar}

<div class="shell">
  {sidebar}
  <div class="backdrop" id="backdrop" hidden></div>

  <main class="main" id="content">
    <div class="home">
      <section class="home-hero">
        <p class="eyebrow">排版优化 · 翻译润色 · 非官方</p>
        <h1>用 C 语言，从零写一个 Windows 桌面程序</h1>
        <p class="byline">
          <span><b>原作者</b>Brooks Miles（theForger）</span>
          <span><b>原译者</b>湛宗儒</span>
          <span><b>本站</b>排版优化与翻译润色</span>
        </p>
        <p class="lede">本站是 theForger's Win32 API 教程简体中文译本的<strong>排版优化与翻译润色版</strong>。排版方面，全站改用无衬线字体，代码块加入语法高亮，两级目录可收起，并提供亮/暗主题与全文搜索；译文方面，在不改变原意与技术准确性的前提下，把英文句式痕迹改写成自然中文，统一繁简与标点，并为函数名、宏、参数补上代码标记。章节顺序与代码示例均与原译本一致。教程本身是一套<strong>基础的 Win32 API 桌面开发教程</strong>，面向会写 C、但尚未接触 Windows 编程的读者，建议从头顺序阅读。</p>
        <div class="home-actions">
          <a class="btn btn-primary" href="start_cn.html">从第 1 章开始<span class="arrow">→</span></a>
          <a class="btn" href="downloads/source.zip" download>下载示例源码 · zip</a>
          <a class="btn btn-ghost external" href="https://winprog.org/tutorial/" target="_blank" rel="noopener noreferrer">英文原站</a>
        </div>
        <ul class="home-stats">
          <li><b>23</b><span>章正文</span></li>
          <li><b>{codes}</b><span>段代码示例</span></li>
          <li><b>16</b><span>张示意图</span></li>
          <li><b>100%</b><span>可离线浏览</span></li>
        </ul>
      </section>

      <section class="home-notes">
        <div class="note-col">
          <h3>本站做了什么</h3>
          <p>两件事：一是排版优化——无衬线字体与中文排版节奏、代码块的语法高亮与一键复制、可收起的两级目录、亮/暗主题、全文搜索、桌面与移动端适配；二是翻译润色——改写拗口的英文式长句、补充术语解释、统一繁简与标点、标注行内代码。章节顺序与代码示例未作改动。</p>
        </div>
        <div class="note-col">
          <h3>致谢</h3>
          <p>感谢原作者 Brooks Miles（theForger）撰写并长期维护这套教程，感谢原译者湛宗儒完成简体中文翻译。原文与译文的著作权归原作者与原译者所有；本站是在其基础上的排版优化与翻译润色，非官方发布，也不代表原作者或原译者的观点。</p>
        </div>
      </section>

      <p class="home-foot-note">原文：theForger's Win32 API Tutorial（<a href="https://winprog.org/tutorial/" class="external" target="_blank" rel="noopener noreferrer">winprog.org</a>）· 原作者 Brooks Miles · 简体中文译本：湛宗儒<br>本站为排版优化与翻译润色版本，非官方发布。Copyright © 1998-2008, Brook Miles. All rights reserved.</p>
    </div>
  </main>
</div>

{search}
{scripts}
</body>
</html>
"""


def page_description(data, title):
    """取正文中第一段像「人话」的句子作摘要，跳过项目名与技术报错串。"""
    text = ce.norm_punct(ce.to_hans(re.sub(r'\s+', ' ', data.get('text', ''))), '', '')
    text = text.strip()

    # 去掉开头的「范例：simple_window」与重复的标题
    text = re.sub(r'范例[:：][A-Za-z0-9_]+', '', text)
    strip_punct = lambda x: re.sub(r'[：:，,。．、\s]', '', x)
    def drop_prefix(text, head):
        head_norm = strip_punct(head)
        if not head_norm or not strip_punct(text).startswith(head_norm):
            return text
        i = j = 0
        while j < len(head_norm) and i < len(text):
            if strip_punct(text[i]):
                j += 1
            i += 1
        return text[i:]

    text = drop_prefix(text, title)
    for _id, head in sorted(data.get('outline', []), key=lambda x: -len(x[1])):
        text = drop_prefix(text, head)

    # 按句切分，取第一句汉字足够多的作为摘要
    cjk = re.compile(r'[\u4e00-\u9fff]')
    for seg in re.split(r'(?<=[。？！])', text):
        seg = seg.strip().strip('，。；：、').strip()
        cjk_n = len(cjk.findall(seg))
        if cjk_n >= 12 and cjk_n >= len(seg) * 0.55:
            if len(seg) > 100:
                seg = seg[:100] + '……'
            return '%s：%s' % (title, seg)

    return '%s｜theForger\'s Win32 API 教程简体中文版' % title


def page_keywords(title, group):
    keys = ['Win32 API', 'Windows 编程', 'C 语言', '桌面开发', title, group,
            'Win32 教程', 'API 入门']
    seen, out = set(), []
    for k in keys:
        k = k.strip()
        if k and k not in seen:
            seen.add(k)
            out.append(k)
    return ','.join(out)


def _abs(name):
    return (SITE_URL + name) if SITE_URL else name


def jsonld_article(title, desc, group, no, fname):
    import json as _json
    data = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": title,
        "description": desc,
        "inLanguage": "zh-CN",
        "url": _abs(fname),
        "position": no,
        "author": {"@type": "Person", "name": "Brooks Miles", "alternateName": "theForger"},
        "translator": {"@type": "Person", "name": "湛宗儒"},
        "isPartOf": {
            "@type": "Book",
            "name": SITE_NAME,
            "inLanguage": "zh-CN",
            "numberOfPages": len(CHAPTERS),
        },
        "publisher": {"@type": "Organization", "name": SITE_NAME},
    }
    crumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "教程首页", "item": _abs('index.html')},
            {"@type": "ListItem", "position": 2, "name": group},
            {"@type": "ListItem", "position": 3, "name": title, "item": _abs(fname)},
        ],
    }
    return (_json.dumps(data, ensure_ascii=False) + '</script>\n<script type="application/ld+json">'
            + _json.dumps(crumb, ensure_ascii=False))


def jsonld_home():
    import json as _json
    data = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": SITE_NAME,
        "description": SITE_DESC,
        "inLanguage": "zh-CN",
        "url": _abs('index.html'),
        "hasPart": [
            {"@type": "TechArticle", "headline": t, "url": _abs(f), "position": i}
            for i, (f, t, _g) in enumerate(CHAPTERS, 1)
        ],
    }
    return _json.dumps(data, ensure_ascii=False)


def page_toc_html(items):
    if len(items) < 2:
        return ''
    lis = '\n'.join('        <li><a href="#%s">%s</a></li>' % (i, esc(t))
                     for i, t in items)
    return ('<aside class="pagetoc" id="pageToc">\n'
            '  <div class="pagetoc-tab" aria-hidden="true">\n'
            '    <svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h10M4 17h6"/></svg>\n'
            '    <span>本页</span>\n'
            '  </div>\n'
            '  <nav class="pagetoc-panel" aria-label="本页目录">\n'
            '    <p class="pagetoc-title">本页目录</p>\n'
            '    <ol class="pagetoc-list">\n%s\n    </ol>\n'
            '  </nav>\n'
            '</aside>' % lis)


def nav_html(active):
    parts = []
    last = None
    for i, (f, title, group) in enumerate(CHAPTERS, 1):
        if group != last:
            if last is not None:
                parts.append('  </div>')
            parts.append('  <div class="toc-group">')
            parts.append('    <p class="toc-group-title">%s</p>' % group)
            last = group
        cls = 'toc-item is-active' if f == active else 'toc-item'
        cur = ' aria-current="page"' if f == active else ''
        parts.append('    <a class="%s" href="%s"%s><span class="toc-num">%02d</span>'
                     '<span class="toc-title">%s</span></a>' % (cls, f, cur, i, title))
    parts.append('  </div>')
    return '\n'.join(parts)


def pager_html(idx):
    parts = ['<nav class="pager" aria-label="章节导航">']
    if idx > 0:
        f, t, _ = CHAPTERS[idx - 1]
        parts.append('<a class="pager-link pager-prev" href="%s"><span class="pager-dir">上一章</span>'
                     '<span class="pager-title">%s</span></a>' % (f, t))
    else:
        parts.append('<span class="pager-link is-empty"></span>')
    if idx < len(CHAPTERS) - 1:
        f, t, _ = CHAPTERS[idx + 1]
        parts.append('<a class="pager-link pager-next" href="%s"><span class="pager-dir">下一章</span>'
                     '<span class="pager-title">%s</span></a>' % (f, t))
    else:
        parts.append('<span class="pager-link is-empty"></span>')
    parts.append('</nav>')
    return ''.join(parts)


def word_count(text):
    cn = len(re.findall(r'[\u4e00-\u9fff]', text))
    words = len(re.findall(r'[A-Za-z0-9_]+', text))
    total = cn + words
    return ('%.1f 千' % (total / 1000.0)) if total >= 1000 else str(total)


def build_home(code_total):
    html_doc = HOME.format(theme_boot=THEME_BOOT,
                           topbar=TOPBAR.format(toggle=NAV_TOGGLE),
                           sidebar=sidebar_html(None),
                           canonical=('<link rel="canonical" href="%s">' % esc_attr(SITE_URL + 'index.html')) if SITE_URL else '',
                           homejsonld=jsonld_home(),
                           codes=code_total,
                           search=SEARCH_MODAL,
                           scripts=SCRIPTS)
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(html_doc)


def build():
    os.makedirs(os.path.join(OUT, 'assets', 'js'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'assets', 'css'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'assets', 'img'), exist_ok=True)

    pages = []
    code_total = 0
    for idx, (fname, nav_title, group) in enumerate(CHAPTERS):
        data = transform(fname)
        code_total += len(data['codes'])
        title = re.sub(r'\s+', ' ', data['title']).strip() or nav_title
        desc = page_description(data, title)
        html_doc = PAGE.format(
            title=esc(title),
            desc=esc_attr(desc),
            keywords=esc_attr(page_keywords(title, group)),
            canonical=('<link rel="canonical" href="%s">' % esc_attr(SITE_URL + fname)) if SITE_URL else '',
            jsonld=jsonld_article(title, desc, group, idx + 1, fname),
            theme_boot=THEME_BOOT,
            topbar=TOPBAR.format(toggle=NAV_TOGGLE),
            sidebar=sidebar_html(fname),
            nav=nav_html(fname),
            group=group,
            h1=esc(title),
            no=idx + 1,
            words=word_count(data['text']),
            hero=data['hero'],
            body=data['body'],
            pager=pager_html(idx),
            pagetoc=page_toc_html(data['outline']),
            search=SEARCH_MODAL,
            scripts=SCRIPTS,
        )
        with open(os.path.join(OUT, fname), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(html_doc)
        pages.append((fname, title, group, idx))
        print('built %-26s %s' % (fname, title))

    build_home(code_total)
    print('built index.html          %d 段代码' % code_total)

    index = []
    for fname, title, group, idx in pages:
        soup = BeautifulSoup(open(os.path.join(OUT, fname), encoding='utf-8').read(), 'html.parser')
        body = soup.find('div', class_='article-body')
        sections = [{'a': '', 'h': title, 'x': '', 'c': ''}]
        for el in body.find_all(['h2', 'p', 'li', 'aside', 'pre'], recursive=True):
            if el.name == 'h2':
                sections.append({'a': el.get('id', ''), 'h': el.get_text(' ', strip=True), 'x': '', 'c': ''})
            elif el.name == 'pre':
                sections[-1]['c'] += ' ' + el.get_text(' ', strip=True)
            else:
                sections[-1]['x'] += ' ' + el.get_text(' ', strip=True)
        index.append({'u': fname, 'n': idx + 1, 't': title, 'g': group, 's': sections})

    with open(os.path.join(OUT, 'assets', 'js', 'search-index.js'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('window.WP_SEARCH_INDEX = ')
        json.dump(index, fh, ensure_ascii=False, separators=(',', ':'))
        fh.write(';\n')
    if SITE_URL:
        urls = ['index.html'] + [f for f, _t, _g in CHAPTERS]
        body = '\n'.join('  <url><loc>%s</loc><changefreq>monthly</changefreq>'
                         '<priority>%s</priority></url>'
                         % (esc_attr(SITE_URL + u), '1.0' if u == 'index.html' else '0.8')
                         for u in urls)
        with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                     + body + '\n</urlset>\n')
        print('sitemap.xml 已生成（SITE_URL=%s）' % SITE_URL)
    else:
        print('未设置 SITE_URL，跳过 sitemap.xml（robots.txt 仍会生成）')

    with open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('User-agent: *\nAllow: /\n')
        if SITE_URL:
            fh.write('\nSitemap: %ssitemap.xml\n' % SITE_URL)

    print('search index: %d pages, %.1f KB'
          % (len(index), os.path.getsize(os.path.join(OUT, 'assets', 'js', 'search-index.js')) / 1024.0))


if __name__ == '__main__':
    build()
