#!/usr/bin/env bash
# 重新生成博客页面。改完文章后执行 ./deploy.sh，刷新网页即可看到更新。
set -euo pipefail
cd "$(dirname "$0")"
DOMAIN="$(grep -E '^BLOG_DOMAIN=' deploy/.env | tail -1 | cut -d= -f2- | tr -d '[:space:]')"
hugo --gc --minify --cleanDestinationDir --baseURL "https://${DOMAIN}/"
echo "构建完成：$(date '+%F %T')  https://${DOMAIN}"
