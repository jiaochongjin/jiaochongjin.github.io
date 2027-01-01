# 焦崇金 · 个人主页

基于 GitHub Pages 的个人网站，访问地址：<https://jiaochongjin.github.io>

## 结构

- `index.html`：单文件站点（内联 CSS/JS，无构建步骤）
- `assets/avatar.png`：站点头像（同时用作导航栏图标与 favicon）
- 项目区通过 GitHub 公开 API（`/users/jiaochongjin/repos`）实时读取全部公开仓库，按最近更新时间排序；接口不可用时使用内置兜底数据
- 站点仓库本身（`jiaochongjin.github.io`）不显示在项目列表中

## 更新方式

直接修改 `index.html` 并推送到 `main` 分支，GitHub Pages 会自动重新发布（约 1 分钟生效）。
