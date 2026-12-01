# theForger's Win32 API 教程（简体中文）· 排版优化与翻译润色版

theForger's Win32 API 教程简体中文译本的**排版优化与翻译润色版**：版面重做，译文在不改变原意与技术准确性的前提下改写为自然中文。章节顺序与代码示例均与原译本一致。

> **在线访问：<https://holmesz.github.io/win32-tutorial-theForger-zh/>**
>
> 纯静态站点，也可克隆仓库后在本地打开，或部署到任意静态托管。

## 做了什么

- **译文润色**：改写英文式长句与生硬直译，补充术语解释（句柄、消息队列、DC、陷阱与边界条件），统一繁简与标点，为函数名、宏、参数补上行内代码标记
- **无衬线字体**：全站替换原站的宋体 + 表格布局，正文与代码分别使用无衬线、等宽字体栈，重排字号、行高与间距
- **代码高亮**：109 个代码块统一美化，C 语法着色、语言标签、一键复制，支持横向滚动
- **目录可收起**：两级分组目录，默认全展开，桌面端可收起侧栏，移动端为抽屉；进入章节时自动滚动到当前项
- **页内小目录**：页面右侧悬浮标签，鼠标移上去展开当前章节的小节列表，移开自动收起，滚动时高亮所在小节
- **亮/暗主题**：Visual Studio 风格的明暗两套配色，跟随系统偏好并可手动切换
- **全文搜索**：本地索引，支持中文与 API 名称，`/` 唤起
- 响应式布局、打印样式、离线可用（无 CDN、无外部字体）

## 内容

23 章，5 个分组（基础 / 创建一个简单应用 / 图形设备接口 / 工具与文档 / 附表），16 张原站示意图，附示例源码包 `downloads/source.zip`。

23 章中已有 18 章重新润色译文（第 1–18 章），其余章节保留原译措辞，只做字符、标点与代码标记的规范化；源文被拆分的相邻代码片段已合并显示。

## SEO

每个页面都带完整的页面级 SEO 信息：

- 独立 `<title>` 与 `<meta name="description">`（取自正文首段，非模板套话）
- `keywords`、`robots`（`index,follow`）、`author`
- Open Graph 与 Twitter Card 摘要
- JSON-LD 结构化数据：章节页为 `TechArticle` + `BreadcrumbList`（含作者、译者、所属书籍），首页为 `CollectionPage` 并列出全部 23 章
- `robots.txt` 已生成；`sitemap.xml` 需部署后设置站点地址再生成（见下）

站点地址在 `_build/build.py` 顶部的 `SITE_URL` 中设置（末尾带斜杠），重新构建即会补上 `canonical` 链接、`sitemap.xml` 与 robots 里的 sitemap 声明：

```python
SITE_URL = 'https://<用户名>.github.io/win32-tutorial-theForger-zh/'
```

## 本地查看

```bash
# 方式一：直接双击
open index.html        # macOS
start index.html       # Windows

# 方式二：本地静态服务器
python -m http.server 8000
```

## 目录结构

```
.
├── index.html            # 首页
├── start_cn.html …       # 23 个章节页
├── assets/
│   ├── css/site.css      # 主题变量与全部样式
│   ├── js/app.js         # 主题、目录、搜索、复制
│   ├── js/prism-*.js     # 本地打包的 Prism
│   ├── js/search-index.js
│   └── img/              # 16 张示意图
└── downloads/source.zip  # 官方示例源码
```

## 致谢与版权

感谢原作者 **Brooks Miles（theForger）** 撰写并长期维护这套教程，感谢原译者 **湛宗儒** 完成简体中文翻译。

原文：<https://winprog.org/tutorial/>
Copyright © 1998-2008, Brook Miles. All rights reserved.

本项目仅为排版优化与翻译润色，非官方发布，与原作者、原译者无隶属关系；原文与译文的著作权归原作者与原译者所有。若权利人认为本仓库有不妥之处，请提 Issue 联系删除。

## 重新构建

站点由 `_build/build.py` 从原站页面快照生成，改写稿位于 `_build/overrides/`：

```bash
pip install beautifulsoup4 opencc-python-reimplemented
python _build/build.py     # 生成 win32-tutorial-theForger-zh/
python _build/verify.py    # 一致性、链接与标点校验
```
