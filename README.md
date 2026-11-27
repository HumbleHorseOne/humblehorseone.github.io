# HumbleHorseOne

個人部落格：<https://humblehorseone.github.io/>

使用 **Hugo + PaperMod** 透過 GitHub Actions 自動建置並發布至 GitHub Pages（`gh-pages` 分支）。

## 如何新增文章

1. 在 `content/posts/` 底下建立一個 `.md` 檔案（也可以自訂子資料夾分類，例如 `content/posts/food/my-post.md`）。
2. 文章開頭加上基本資訊（Frontmatter）：

```markdown
---
title: "文章標題"
date: 2026-11-27
tags: ["生活", "隨筆"]
---

這裡開始寫文章內容...
```

> 想要暫存草稿、先不公開發布，只要加上 `draft: true` 即可。

3. 推送到 GitHub：

```bash
git add .
git commit -m "Add new post"
git push
```

推送後約 30 秒，網站就會自動更新上線。

## 修改首頁說明或網站標題

- 修改首頁簡介：直接編輯 `content/_index.md`。
- 修改網站名稱或選單：編輯根目錄的 `hugo.toml`。
