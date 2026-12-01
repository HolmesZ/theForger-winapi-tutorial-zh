# -*- coding: utf-8 -*-
"""正文文本加工：简繁统一、标点规范化、中英混排空格、行内代码标注。"""
import re
import html as htmlmod
from opencc import OpenCC

_CC = OpenCC('t2s')

esc = lambda s: htmlmod.escape(s, quote=False)

# 保持原样、不加行内代码标记的通用词
PLAIN_WORDS = {
    'Windows', 'Win32', 'Win16', 'API', 'GDI', 'MFC', 'SDK', 'IDE', 'DLL', 'EXE',
    'MSDN', 'Visual', 'Studio', 'Basic', 'Java', 'IRC', 'PayPal', 'CD', 'CPU',
    'Vista', 'NT', 'DOS', 'UNIX', 'Netscape', 'Borland', 'Microsoft',
    'MDI', 'SDI', 'UI', 'ID', 'OK', 'Cancel',
}

# 常见 Win32 类型、消息与常量
TYPE_WORDS = """
HWND HINSTANCE HICON HCURSOR HBRUSH HMENU HDC HBITMAP HANDLE HKEY HMODULE HMONITOR
UINT DWORD WORD BYTE BOOL LPSTR LPCSTR LPWSTR LPCWSTR LPVOID LPTSTR LPCTSTR
WPARAM LPARAM LRESULT ATOM COLORREF RECT POINT SIZE MSG WNDCLASSEX WNDCLASS
CREATESTRUCT PAINTSTRUCT HDROP TCHAR LONG SHORT FLOAT INT VOID
WM_COMMAND WM_PAINT WM_CLOSE WM_DESTROY WM_CREATE WM_INITDIALOG WM_NOTIFY
""".split()

_IDENT_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')

# 通用模式：宏、函数调用、文件名
_GENERIC_PATTERNS = [
    r'[A-Z][A-Za-z0-9_]*\(\s*\)',                                     # GetMessage() 含空括号
    r'[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+',                                   # WM_PAINT / IDI_APPLICATION
    r'[A-Z]{2,4}_\*',                                                  # CS_* / WS_* 通配写法
    r'[A-Z][A-Za-z0-9_]*(?=\()',                                       # CreateWindowEx(
    r'[A-Za-z0-9_\-]+\.(?:c|h|rc|cpp|def|zip|ico|bmp|gif|txt|dll|exe)',  # simple_window.c
]

_CJK = r'\u4e00-\u9fff'


def _is_cjk(ch):
    if not ch:
        return False
    o = ord(ch)
    return 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF


def to_hans(text):
    """繁体转简体；「著」在教程语境中均为时态助词，统一作「着」。"""
    return _CC.convert(text).replace('著', '着')


def _dots(m):
    run = m.group(0)
    if len(run) >= 3:
        return '……'
    return '。' if '.' in run else '……'


def norm_punct(text, prev='', nxt=''):
    """中文标点规范化，prev/nxt 为同一段落的相邻可见字符。"""
    if not text:
        return text
    if len(text) >= 2 and set(text) <= {'.', '．'} and _is_cjk(prev):
        return '……'
    # 连续的点一律视为省略号（源文常用「．．」「...」代替省略号）
    text = re.sub(r'[.．]{2,}', _dots, text)
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        left = text[i - 1] if i > 0 else prev
        right = text[i + 1] if i + 1 < n else nxt
        if ch == '．':
            ch = '。'
        elif ch == ':' and _is_cjk(left):
            ch = '：'
        elif ch == ';' and _is_cjk(left):
            ch = '；'
        elif ch == '!' and _is_cjk(left):
            ch = '！'
        elif ch == '?' and _is_cjk(left):
            ch = '？'
        elif ch == '.' and _is_cjk(left) and (
                right == '' or _is_cjk(right) or right.isspace()
                or right in '（(' or right.isupper()):
            ch = '。'
        out.append(ch)
    return ''.join(out)


def space_cjk_latin(text):
    """中英文之间补空格。"""
    text = re.sub(r'([' + _CJK + r'])([A-Za-z0-9])', r'\1 \2', text)
    text = re.sub(r'([A-Za-z0-9])([' + _CJK + r'])', r'\1 \2', text)
    return re.sub(r' {2,}', ' ', text)


def build_ident_re(vocab):
    words = []
    for w in sorted(vocab, key=len, reverse=True):
        if w in PLAIN_WORDS or len(w) < 3 or not _IDENT_RE.match(w):
            continue
        words.append(re.escape(w))
    alts = list(_GENERIC_PATTERNS) + words
    return re.compile(r'(?<![A-Za-z0-9_])(?:' + '|'.join(alts) + r')(?![A-Za-z0-9_])')


def collect_vocab(codes):
    """从本页代码块提取标识符，作为正文行内标注的词表。"""
    vocab = set(TYPE_WORDS)
    for code in codes:
        # 结构体成员（wc.style / p->hwnd 形式）也纳入标注
        for mem in re.findall(r'(?:\.|->)\s*([a-z][A-Za-z0-9_]{3,})', code):
            vocab.add(mem)
        for tok in re.findall(r'[A-Za-z_][A-Za-z0-9_]{2,}', code):
            if tok in PLAIN_WORDS:
                continue
            if re.search(r'[A-Z]', tok[1:]) or tok.isupper() or tok in {'hwnd', 'hdc', 'msg'}:
                vocab.add(tok)
    return vocab


def render_text(raw, prev, nxt, ident_re=None):
    text = to_hans(raw)
    text = norm_punct(text, prev, nxt)
    text = space_cjk_latin(text)
    if ident_re is None:
        return esc(text)
    out, last = [], 0
    for m in ident_re.finditer(text):
        if m.start() == m.end():
            continue
        out.append(esc(text[last:m.start()]))
        out.append('<code>%s</code>' % esc(m.group(0)))
        last = m.end()
    out.append(esc(text[last:]))
    return ''.join(out)
