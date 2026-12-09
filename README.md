# 微积分上册知识树

按《微积分（第三版）》上册编排的交互式复习画布。四章 36 节，含解题条件、方法、文字自测和讲义题解。可按题型或节号搜索，练习答案默认折叠。

## 打开网页

直接用浏览器打开 `index.html` 即可离线使用。保留同级的 `app.js`、`styles.css` 和 `assets/`，它们负责交互、样式和配套题图。

## 改内容和界面

| 文件 | 修改内容 |
| --- | --- |
| `data/sections.json` | 教材节次和页码、题面分支、判断条件、解题方法与关联题号 |
| `data/knowledge.txt` | 知识点、公式和每节的文字自测 |
| `build.py` | 全书入口、跨节辨析、章节复盘和页面生成 |
| `app.js` | 搜索、分支展开、缩放、拖动和练习展示 |
| `styles.css` | 字体、颜色、间距、连线和窄屏样式 |
| `assets/exercises.js` | 讲义例题的 WebP 题干与解析，每个题号按题干、解析的顺序保存 |

改动节次、知识点或页面生成逻辑后，用 Python 3.9 或更新版本重新生成网页。在源码目录运行：

```sh
python3 build.py
```

生成文件是 `index.html`。提交时将它和改过的源文件一起提交，这样克隆仓库后可以直接预览。只改 `app.js` 或 `styles.css` 时，保存后刷新浏览器即可。

`knowledge.txt` 中，`@节号|教材习题页` 开始一个小节，普通行为 `标题|正文`，练习行为 `?题名|出处|题干|提示|解析`。正文可含竖线。公式可用 `«»` 包裹，`^{...}` 表示上标，`_{...}` 表示下标。

## 出处资料

代码包保留出处页码和网页内练习。两本原书及配套 PDF 留在本地。需要从页面打开 PDF 时，可把自己的同名文件放入项目的 `references/` 文件夹，再运行 `python3 build.py`。文件名在 `build.py` 的来源常量中。Git 会忽略此目录中的本地资料。

## 在 GitHub 上继续修改

1. 将解压后文件夹中的内容上传到仓库根目录，保留 `assets/` 和 `data/` 的目录结构。
2. 用 GitHub Desktop 克隆仓库到本机。回到 Codex 桌面端，把克隆后的目录作为本地项目打开。
3. 在这个项目中发出修改要求。检查改动后，再提交并推送到 GitHub。

[GitHub 上传文件](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository) · [GitHub Desktop 克隆仓库](https://docs.github.com/en/desktop/adding-and-cloning-repositories/cloning-and-forking-repositories-from-github-desktop) · [Codex 本地项目](https://learn.chatgpt.com/docs/projects#use-local-projects-for-folders-and-codebases)
