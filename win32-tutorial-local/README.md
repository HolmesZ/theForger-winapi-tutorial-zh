# theForger's Win32 API 教程（简体中文）· 排版优化版

theForger's Win32 API 教程简体中文译本的**排版与阅读体验优化版**。正文、章节顺序与代码示例均与原译本一致，改动集中在呈现层。

> 纯静态站点，可直接部署到 GitHub Pages 或任意静态托管。

## 做了什么

- **无衬线字体**：全站替换原站的宋体 + 表格布局，正文与代码分别使用无衬线、等宽字体栈，重排字号、行高与间距
- **代码高亮**：109 个代码块统一美化，C 语法着色、语言标签、一键复制，支持横向滚动
- **目录可收起**：两级分组目录，默认全展开，桌面端可收起侧栏，移动端为抽屉
- **亮/暗主题**：Visual Studio 风格的明暗两套配色，跟随系统偏好并可手动切换
- **全文搜索**：本地索引，支持中文与 API 名称，`/` 唤起
- 响应式布局、打印样式、离线可用（无 CDN、无外部字体）

## 内容

23 章，5 个分组（基础 / 创建一个简单应用 / 图形设备接口 / 工具与文档 / 附表），16 张原站示意图，附示例源码包 `downloads/source.zip`。

正文文字未作改写，仅将句末的半角句点、冒号等统一为中文标点；源文中被拆分的相邻代码片段做了合并显示。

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

感谢原作者 **Brooks Miles（theForger）** 撰写并长期维护这套教程，感谢译者 **湛宗儒** 完成简体中文翻译。

原文：<https://winprog.org/tutorial/>
Copyright © 1998-2008, Brook Miles. All rights reserved.

本项目仅为排版优化，非官方发布，与原作者、译者无隶属关系；原文与译文的著作权归其各自作者所有。若权利人认为本仓库有不妥之处，请提 Issue 联系删除。
