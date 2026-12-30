# 博客使用说明

Hugo + PaperMod 静态博客，Caddy（Docker）提供 HTTPS。首页有终端打字机、学习统计、页脚每日一句、404 彩蛋和「打 Bug」「数独」两个摸鱼小游戏（见文末）。

## 目录

- `content/posts/` — 文章（Markdown）
- `content/game.md` — 打 Bug 小游戏页面的标题和描述
- `content/sudoku.md` — 数独页面的标题和描述
- `assets/sudoku/puzzles.json` — 数独题库（200 题，简单/中等/困难/炼狱各 50），来自开源项目 nosku（MIT，许可文本 `NOSKU-LICENSE.txt`）
- `hugo.toml` — 站点配置（标题、菜单、主题参数）
- `layouts/` — 自定义模板：首页终端（`_partials/home_info.html`）、游戏页（`game.html`）、数独页（`sudoku.html`）、404（`404.html`）、页脚彩蛋（`_partials/extend_footer.html`）、控制台彩蛋（`_partials/extend_head.html`）
- `assets/css/extended/custom.css` — 所有自定义样式（终端、统计卡、游戏、数独、404）
- `static/avatar.svg` — 站点头像 / favicon
- `deploy/Caddyfile` — 反向代理 / 404 处理
- `deploy/.env` — 域名（`BLOG_DOMAIN`、`OLD_DOMAIN`）+ 照片相册口令哈希（`PHOTOS_PASS_HASH`）；只存在服务器上，不进仓库
- `api/plan_api.py` — 打卡写接口 `/api/plan/*`（systemd 托管，监听 8787）；口令哈希 `api/key.sha256` 只在服务器上，不进仓库
- `deploy.sh` — 构建脚本，构建完自动 commit + push 到 GitHub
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

1. 把新域名的 DNS 配好：`@` 的 A 记录指向本机公网 IP，`www` 做 CNAME 到根域名（或同样加 A 记录）。用 Cloudflare 的话代理要关闭（灰云 / DNS only），否则证书申请会被挡。
2. 修改 `deploy/.env`：`BLOG_DOMAIN=新域名`；`OLD_DOMAIN=旧域名`（旧域名的所有路径会 301 到新域名；不再需要就删掉这行并删 Caddyfile 里对应块）。
3. 执行 `./deploy.sh`，然后 `cd deploy && docker compose up -d --force-recreate`。
4. DNS 生效后 Caddy 会自动申请新域名证书（失败每 60 秒重试一次，不用手动干预）。

## 访问控制

- 当前**无密码**，知道域名就能看；页面仍带 `X-Robots-Tag: noindex, nofollow`，不会被搜索引擎收录。
- 照片相册 `/photos/` 有 basic_auth（用户 `panye`）：口令哈希存在 `deploy/.env` 的 `PHOTOS_PASS_HASH`，`Caddyfile` 里写 `{$PHOTOS_PASS_HASH}`。
- 改相册口令：`docker run --rm caddy:2-alpine caddy hash-password --plaintext '新密码'`，把输出用单引号包起来写进 `deploy/.env` 的 `PHOTOS_PASS_HASH=`，然后 `cd deploy && docker compose up -d --force-recreate`（改 .env 必须重建容器）。
- 整个站点想加密码：在上面的站点块里加 `basic_auth { blog {$SITE_PASS_HASH} }`，同样把哈希放进 `.env`。

## 容器

```bash
cd /root/blog/deploy
docker compose up -d          # 启动
docker compose restart        # 重启
docker logs blog-caddy        # 查看日志
docker compose down           # 停止
```

注意：`deploy/Caddyfile` 是单文件挂载进容器的，改过之后 `caddy reload` 读到的还是旧文件（inode 变了），要 `docker compose up -d --force-recreate` 或 `docker restart blog-caddy` 才生效。只改文章、模板、CSS 时只需要 `./deploy.sh`，不用动容器。

## 首页与彩蛋（想改哪里）

| 想改什么 | 改哪里 |
|---|---|
| 终端里的命令和输出 | `layouts/_partials/home_info.html` 里的 `script` 数组（无 JS 兜底的静态 HTML 同步改） |
| 首页大标题和一句简介 | `hugo.toml` → `[params.homeInfoParams]` |
| 学习统计（篇数 / 字数 / 天数） | 自动计算；天数用浏览器时间实时算 |
| 页脚每日一句 | `layouts/_partials/extend_footer.html` 的 `quotes` 数组 |
| 控制台彩蛋文案 | `layouts/_partials/extend_head.html` |
| 打 Bug 小游戏（时长、速度、最高分键） | `layouts/game.html`：`DURATION`、`spawnDelay()`、`bugLife()`、`BEST_KEY` |
| 404 页文案 | `layouts/404.html` |
| 菜单里的「打 Bug」 | `hugo.toml` → `[[menu.main]]`（`identifier = 'game'`） |
| 头像 / favicon | `static/avatar.svg` |

## GitHub 备份

源码公开镜像：<https://github.com/YEpan-peter/blog>（公开仓库）。**实际托管仍在 VPS**，GitHub 只是备份和展示。

- 主题 PaperMod 是 git submodule（固定到某个提交）：克隆时用 `git clone --recurse-submodules git@github.com:YEpan-peter/blog.git`；改动过主题提交后记得 `git add themes/PaperMod`。
- `./deploy.sh` 构建完会把已跟踪文件的改动自动 commit 并 push 到 GitHub；推送失败只打警告，不影响博客。
- 不在仓库里的东西：`public/`、`resources/`、`deploy/.env`、`api/key.sha256`（打卡口令的 sha256，只在 VPS 上，`.gitignore` 已忽略）。
- VPS 用 deploy key（只对这个仓库有写权限）推送：私钥 `/root/.ssh/id_ed25519_blog`，已写进仓库的 `core.sshCommand`；GitHub 端在仓库 Settings → Deploy keys。
- 想手动推送：`cd /root/blog && git push`。
