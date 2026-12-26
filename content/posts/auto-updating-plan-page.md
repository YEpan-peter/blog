---
title: "给自己的博客做了一个会自动更新的学习计划表"
date: 2026-12-26T23:45:00+08:00
draft: false
tags: ["Hugo", "Caddy", "自动化"]
categories: ["技术"]
summary: "Hugo data + 五十行 Python 小服务 + 去抖重建：勾一下复选框，计划页、打卡日志和首页统计自己更新。"
---

计划表贴在博客里，麻烦的从来不是做页面，是「更新」：每天勾几项就要手改 Markdown 再构建一次，这种流程坚持不过一周。所以这次的要求只有一句——**点一下复选框，剩下的博客自己搞定**。

## 数据放在哪

两个 Hugo data 文件，构建时直接读：

- `data/plan.json`：九周共 63 天、189 项任务，每项有 id（形如 `2026-12-28-1`）、类型（读 / 敲 / 复盘）、预计分钟数和内容；
- `data/progress.json`：只存已经打卡的项目，`{"checked": {"2026-12-28-1": "2026-12-28T21:03:11+08:00"}}`。

所以 `/plan/`、`/log/` 和首页的「计划进度」都是服务端渲染出来的快照，不跑 JS 也是完整页面；JS 只负责把点击发出去、把数字即时改掉。

## 页面

`layouts/plan.html` 一个模板搞定：外层按周折叠（`<details>`），每天一张卡片，每项任务一个 `<input type="checkbox" data-id="...">`，`checked` 由 `progress.json` 渲染。一小段原生 JS 做三件事：点击后 `POST /api/plan/toggle`、重算当天 / 本周 / 总体进度、用浏览器本地日期标出「今天」并自动展开当前周。

## 写接口

`api/plan_api.py`，只用 Python 标准库（`http.server`），systemd 托管，监听 8787：

- `POST /api/plan/toggle`，body 是 `{"id": "...", "done": true}`，请求头带 `X-Plan-Key`；
- 服务端只存口令的 sha256，用 `hmac.compare_digest` 比对；口令在页面第一次勾选时输入，存在浏览器 `localStorage` 里；
- 只接受 `plan.json` 里存在的 id 和布尔值，请求体上限 2KB，写接口只有这一个。

写入成功后不是立刻重建，而是**去抖 2.5 秒**：连点三个勾只会触发一次 `hugo`。构建实测 0.25 秒，写完几秒内 `/plan/`、`/log/`、首页统计全是新的。

```python
def trigger(self):                 # 每次写入调用
    with self._cv:
        self._dirty = True
        self._due = time.monotonic() + DEBOUNCE
        self._cv.notify()

def run(self):                     # 后台线程，等安静 2.5 秒再构建
    while True:
        with self._cv:
            while not self._dirty:
                self._cv.wait()
            while (remain := self._due - time.monotonic()) > 0:
                self._cv.wait(remain)
            self._dirty = False
        subprocess.run(["hugo", "--gc", "--minify",
                        "--baseURL=https://panye.blog/"], cwd="/root/blog")
```

## 请求怎么走

```text
浏览器 ── HTTPS ──▶ Caddy（Docker 容器，静态服务 public/）
                     │  route /api/plan/*  ──▶ host.docker.internal:8787
                     ▼
              plan_api.py（systemd）──▶ data/progress.json
                     │  去抖 2.5s
                     ▼
              hugo 重建 public/ ──▶ Caddy 直接生效（不用 reload）
```

## 踩的四个坑

1. **Caddy 在容器里，反代 `127.0.0.1:8787` 永远是 502。** 给 compose 里的 caddy 加 `extra_hosts: ["host.docker.internal:host-gateway"]`，Caddyfile 写 `reverse_proxy host.docker.internal:8787`；宿主机 API 要绑 `0.0.0.0`，而且 ufw 默认 deny 会把容器过来的流量也挡掉，得加 `ufw allow from 172.16.0.0/12 to any port 8787 proto tcp`。外网访问 8787 已实测超时，只有 Caddy 转进来的能到。
2. **HTTP/1.1 keep-alive 下，返回 401 之前必须把请求体读完。** 不读，残留字节会被当成下一个请求的开头，报一个莫名其妙的 501。
3. **Hugo 0.156 之后 `site.Data` 已经删了**，模板里要写 `hugo.Data`。
4. **Caddyfile 是单文件挂载**，改了之后 `caddy reload` 读到的还是旧 inode，要 `docker compose up -d` 重建容器。

## 顺带：QQ 提醒

VPS 上的 Hermes cron 每天跑两个脚本（`plan_morning.py` / `plan_evening.py`），读同一份 `plan.json` 和 `progress.json`，8:30 发当天任务清单、21:00 催打卡。没有大模型参与，纯粹是脚本拼字符串发出去——和页面看的是同一份数据，不会对不上。

页面在 [`/plan/`](/plan/)，日志在 [`/log/`](/log/)。为什么要学这一轮，写在[上一篇](/posts/nine-week-plan/)里。
