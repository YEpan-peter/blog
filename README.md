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

## 换域名（当前：`panye.blog`；旧域名 `jiexiaomi.cn` 301 跳转到新域名）

1. 把新域名的 DNS 配好：`@` 的 A 记录指向本机 IP `<VPS_IP>`，`www` 做 CNAME 到根域名（或同样加 A 记录）。用 Cloudflare 的话代理要关闭（灰云 / DNS only），否则证书申请会被挡。
2. 修改 `deploy/.env`：`BLOG_DOMAIN=新域名`；`OLD_DOMAIN=旧域名`（旧域名的所有路径会 301 到新域名；不再需要就删掉这行并删 Caddyfile 里对应块）。
3. 执行 `./deploy.sh`，然后 `cd deploy && docker compose up -d --force-recreate`。
4. DNS 生效后 Caddy 会自动申请新域名证书（失败每 60 秒重试一次，不用手动干预）。

## 访问控制

- 当前**无密码**，知道域名就能看；页面仍带 `X-Robots-Tag: noindex, nofollow`，不会被搜索引擎收录。
- 想重新加密码：`docker run --rm caddy:2-alpine caddy hash-password --plaintext '新密码'`，在 `deploy/Caddyfile` 的站点块里加回 `basic_auth { blog <上一步的输出> }`，再 `cd deploy && docker compose up -d --force-recreate`。

## 容器

```bash
cd /root/blog/deploy
docker compose up -d          # 启动
docker compose restart        # 重启
docker logs blog-caddy        # 查看日志
docker compose down           # 停止
```
