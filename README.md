# 博客使用说明

Hugo + PaperMod 静态博客，Caddy（Docker）提供 HTTPS 和访问密码保护。

## 目录

- `content/posts/` — 文章（Markdown）
- `hugo.toml` — 站点配置（标题、菜单、主题参数）
- `deploy/Caddyfile` — 反向代理 / 访问密码
- `deploy/.env` — 域名（`BLOG_DOMAIN`）
- `deploy.sh` — 构建脚本
- `public/` — 构建产物（Caddy 直接托管，自动生成，勿手改）

## 写一篇新文章

```bash
cd /root/blog
hugo new content posts/2026-01-linux-permissions.md
# 编辑 content/posts/2026-01-linux-permissions.md
./deploy.sh
```

front matter 示例：

```yaml
---
title: "Linux 权限入门"
date: 2026-01-10T20:00:00+08:00
draft: false
tags: ["Linux"]
categories: ["学习笔记"]
summary: "一句话摘要，会显示在列表和搜索结果里。"
---
```

注意：`date` 不能晚于当前时间，否则 Hugo 默认不生成这篇文章（未来文章）。草稿保持 `draft: true` 也不会发布。

## 换域名

1. 把新域名的 DNS A 记录解析到本机 IP，并确认 `www` 也指向它。
2. 修改 `deploy/.env` 里的 `BLOG_DOMAIN=新域名`。
3. 执行 `./deploy.sh`，然后 `cd deploy && docker compose up -d --force-recreate`。
4. Caddy 会自动申请新域名证书（80/443 需对外可达）。

## 访问控制

- 用户名 `blog`，密码见 `/root/.blog-credentials`（root 私有，600 权限）。
- 改密码：`docker run --rm caddy:2-alpine caddy hash-password --plaintext '新密码'`，
  把输出替换到 `deploy/Caddyfile` 的 `blog` 后面，再 `cd deploy && docker compose up -d --force-recreate`。

## 容器

```bash
cd /root/blog/deploy
docker compose up -d          # 启动
docker compose restart        # 重启
docker logs blog-caddy        # 查看日志
docker compose down           # 停止
```
