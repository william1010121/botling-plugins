# simple-diff

顯示多檔統一差異。點選上方檔案分頁切換，也可用左右方向鍵。分頁和長程式碼皆可橫向捲動。

Icon: doc.text.magnifyingglass
Sizes: 4x2

在 `<show name="simple-diff">` 中放入 JSON，再以 `</show>` 結尾。兩種輸入皆可加上 `title`（短標題）和 `selected`（初始開啟的完整路徑）。

## 結構化檔案

每個檔案提供 `path`、選填的 `oldPath`、`status`（`modified`、`added`、`deleted`、`renamed`）和 `hunks`。每行的 `t` 為空格、`+` 或 `-`，`text` 保留原始縮排。可用 `old` 和 `new` 指定行號，也可由 hunk 標頭推算。每檔最多顯示前 400 行，增刪統計仍涵蓋完整輸入。

```json
{
  "title": "工作區變更",
  "selected": "src/search.ts",
  "files": [
    {
      "path": "src/search.ts",
      "status": "modified",
      "hunks": [{
        "header": "@@ -18,6 +18,6 @@ export function search(query: string) {",
        "lines": [
          {"t": " ", "text": "  const clean = query.trim();"},
          {"t": "-", "text": "  const limit = 20;", "old": 19},
          {"t": "-", "text": "  const matches = index.find(clean);"},
          {"t": "+", "text": "  const limit = 50;", "new": 19},
          {"t": "+", "text": "  const matches = index.search(clean);"},
          {"t": " ", "text": "  if (!clean) return [];"},
          {"t": " ", "text": "  return matches.slice(0, limit);"},
          {"t": " ", "text": "}"}
        ]
      }]
    },
    {
      "path": "src/empty-state.css",
      "status": "added",
      "hunks": [{
        "header": "@@ -0,0 +1,4 @@",
        "lines": [
          {"t": "+", "text": ".empty-state {"},
          {"t": "+", "text": "  display: grid;"},
          {"t": "+", "text": "  place-items: center;"},
          {"t": "+", "text": "}"}
        ]
      }]
    },
    {
      "path": "docs/legacy.md",
      "status": "deleted",
      "hunks": [{
        "header": "@@ -1,3 +0,0 @@",
        "lines": [
          {"t": "-", "text": "# 舊版搜尋"},
          {"t": "-", "text": ""},
          {"t": "-", "text": "請輸入完整關鍵字。"}
        ]
      }]
    },
    {"path": "docs/search-guide.md", "oldPath": "docs/search.md", "status": "renamed", "hunks": []}
  ]
}
```

## 原始 unified diff

把 `git diff` 或 `git show --format=` 的差異文字填入 `diff` 字串。二進位檔案會顯示提示，檔尾缺少換行的標記會保留。

```json
{
  "diff": "diff --git a/src/search.ts b/src/search.ts\n--- a/src/search.ts\n+++ b/src/search.ts\n@@ -19 +19 @@\n-  const limit = 20;\n+  const limit = 50;\n"
}
```
