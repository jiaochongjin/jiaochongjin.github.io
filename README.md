# 焦崇金 · 个人主页

基于 GitHub Pages 的个人网站，访问地址：<https://jiaochongjin.github.io>

## 设计参考

界面视觉遵循 `awesome-design-md` 的 Apple DESIGN.md：黑色 44px 全局导航、白色/羊皮纸色/近黑色全幅 tile 交替、单一 Action Blue、18px 卡片圆角、无装饰渐变与卡片阴影，正文 17px、标题 600 字重、仅头像使用产品级投影。

## 结构

- `index.html`：单文件站点（内联 CSS/JS，无构建步骤）
- `assets/avatar.png`：站点头像（同时用作导航栏图标与 favicon）
- `data/repos.json`：云端定时同步生成的公开仓库数据（由 GitHub API 抓取，含 `generated_at` 同步时间）
- `scripts/sync_repos.py`：同步脚本，拉取 `jiaochongjin` 的全部公开仓库并提交 `data/repos.json`
- `.github/workflows/sync-repos.yml`：GitHub Actions 工作流，每日云端定时执行同步脚本
- 站点仓库本身（`jiaochongjin.github.io`）不显示在项目列表中

## 数据更新机制

1. **云端定时同步（每日一次）**：GitHub Actions 工作流 `Sync public repos` 按计划（北京时间每日 07:30，cron `30 23 * * *`）在 GitHub 云端运行 `scripts/sync_repos.py`，调用 GitHub 公开 API 重新生成 `data/repos.json`；内容有变化才提交到 `main`，GitHub Pages 随即自动重新发布。不依赖任何本地电脑开机，也可在 Actions 页面手动触发（`workflow_dispatch`）
2. **打开页面时**：先读取 `data/repos.json`（显示"数据同步于 …"），随后调用 GitHub 实时接口刷新为最新
3. **页面保持打开时**：每 5 分钟自动刷新一次；切回标签页时也会检查更新
4. 接口全部不可用时使用内置兜底数据

## 站点内容更新方式

直接修改 `index.html` 并推送到 `main` 分支，GitHub Pages 会自动重新发布（约 1 分钟生效）。
