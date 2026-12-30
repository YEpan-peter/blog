#!/usr/bin/env bash
# 重新生成博客页面。改完文章后执行 ./deploy.sh，刷新网页即可看到更新。
set -euo pipefail
cd "$(dirname "$0")"
DOMAIN="$(grep -E '^BLOG_DOMAIN=' deploy/.env | tail -1 | cut -d= -f2- | tr -d '[:space:]')"
hugo --gc --minify --cleanDestinationDir --baseURL "https://${DOMAIN}/"
echo "构建完成：$(date '+%F %T')  https://${DOMAIN}"

# 同步到 GitHub（公开源码镜像）。失败只提示，不影响博客本身。
if git remote get-url origin >/dev/null 2>&1; then
  if [ -n "$(git status --porcelain)" ]; then
    git add -A
    git commit -q -m "更新：$(date '+%F %T')" || true
  fi
  if git push -q origin main 2>/dev/null; then
    echo "已推送 GitHub：$(git rev-parse --short HEAD)"
  else
    echo "警告：推送到 GitHub 失败（本地已提交，稍后 git push 即可）" >&2
  fi
fi
