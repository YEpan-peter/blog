#!/usr/bin/env python3
"""panye.blog 学习计划 API（仅监听 127.0.0.1:8787，由 Caddy 反代 /api/plan/*）。

GET  /api/plan/progress  -> {"checked": {taskId: "2026-12-28T21:03:11+08:00"}, "updated": "..."}
GET  /api/plan/health    -> {"ok": true}
POST /api/plan/toggle    body {"id": "<taskId>", "done": true|false}  header: X-Plan-Key
     done=true 记录当前时间；done=false 删除记录。写入成功后去抖 2.5 秒，
     自动在 /root/blog 执行 hugo 重建 public/（首页、/plan/、/log/ 全部更新）。

状态文件：data/progress.json；口令哈希：api/key.sha256（sha256(口令)）。
"""
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = "/root/blog"
DATA = os.path.join(ROOT, "data")
PROGRESS = os.path.join(DATA, "progress.json")
PLAN = os.path.join(DATA, "plan.json")
KEYFILE = os.path.join(ROOT, "api", "key.sha256")
HOST = os.environ.get("PLAN_API_HOST", "0.0.0.0")
PORT = int(os.environ.get("PLAN_API_PORT", "8787"))
DEBOUNCE = 2.5
MAX_BODY = 2048
TZ = timezone(timedelta(hours=8))
BASE_URL = "https://panye.blog/"
ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-\d$")


def now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def log(msg: str) -> None:
    print(f"[{now_iso()}] {msg}", flush=True)


def load_plan_ids() -> set:
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    ids = set()
    for day in plan["days"]:
        for task in day["tasks"]:
            ids.add(task["id"])
    return ids


def load_progress() -> dict:
    try:
        with open(PROGRESS, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("checked"), dict):
            raise ValueError("bad shape")
        return data
    except FileNotFoundError:
        return {"checked": {}, "updated": None}
    except Exception as e:  # 损坏时不让服务挂掉
        log(f"progress.json 读取失败，按空进度处理: {e!r}")
        return {"checked": {}, "updated": None}


def save_progress(data: dict) -> None:
    tmp = PROGRESS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, PROGRESS)


class Builder(threading.Thread):
    """去抖后执行 hugo 重建。"""

    def __init__(self) -> None:
        super().__init__(daemon=True, name="hugo-builder")
        self._cv = threading.Condition()
        self._dirty = False
        self._due = 0.0

    def trigger(self) -> None:
        with self._cv:
            self._dirty = True
            self._due = time.monotonic() + DEBOUNCE
            self._cv.notify()

    def run(self) -> None:
        while True:
            with self._cv:
                while not self._dirty:
                    self._cv.wait()
                while True:
                    remain = self._due - time.monotonic()
                    if remain <= 0:
                        break
                    self._cv.wait(remain)
                self._dirty = False
            t0 = time.monotonic()
            try:
                r = subprocess.run(
                    ["hugo", "--gc", "--minify", f"--baseURL={BASE_URL}"],
                    cwd=ROOT, capture_output=True, text=True, timeout=120,
                )
                if r.returncode == 0:
                    log(f"hugo 重建完成 {time.monotonic() - t0:.2f}s")
                else:
                    log(f"hugo 失败 rc={r.returncode}: {(r.stderr or r.stdout)[-800:]}")
            except Exception as e:
                log(f"hugo 异常: {e!r}")


PLAN_IDS = load_plan_ids()
KEY_HASH = ""
try:
    with open(KEYFILE, encoding="utf-8") as f:
        KEY_HASH = f.read().strip().lower()
except FileNotFoundError:
    log(f"警告：{KEYFILE} 不存在，所有写操作都会被拒绝")

STATE_LOCK = threading.Lock()
BUILDER = Builder()


def check_key(provided: str) -> bool:
    if not KEY_HASH or not provided:
        return False
    digest = hashlib.sha256(provided.strip().encode("utf-8")).hexdigest()
    return hmac.compare_digest(digest, KEY_HASH)


class Handler(BaseHTTPRequestHandler):
    server_version = "plan-api/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 精简日志
        log("%s %s" % (self.address_string(), fmt % args))

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path.split("?")[0] == "/api/plan/progress":
            with STATE_LOCK:
                data = load_progress()
            self._send(200, data)
            return
        if self.path.split("?")[0] == "/api/plan/health":
            self._send(200, {"ok": True, "tasks": len(PLAN_IDS), "time": now_iso()})
            return
        self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:
        path = self.path.split("?")[0]
        if path != "/api/plan/toggle":
            self._send(404, {"ok": False, "error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = -1
        if n < 0 or n > MAX_BODY:
            self.close_connection = True
            self._send(413, {"ok": False, "error": "payload too large"})
            return
        # 必须先把请求体读完，否则 keep-alive 连接上的下一个请求会被残留字节污染
        raw = self.rfile.read(n) if n else b""
        if not check_key(self.headers.get("X-Plan-Key", "")):
            self._send(401, {"ok": False, "error": "bad key"})
            return
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send(400, {"ok": False, "error": "bad json"})
            return
        if not isinstance(body, dict):
            self._send(400, {"ok": False, "error": "bad json"})
            return
        tid = body.get("id")
        done = body.get("done")
        if not isinstance(tid, str) or not ID_RE.match(tid) or tid not in PLAN_IDS:
            self._send(400, {"ok": False, "error": "unknown task id"})
            return
        if not isinstance(done, bool):
            self._send(400, {"ok": False, "error": "'done' must be boolean"})
            return

        with STATE_LOCK:
            data = load_progress()
            if done:
                ts = now_iso()
                data["checked"][tid] = ts
            else:
                ts = None
                data["checked"].pop(tid, None)
            data["updated"] = now_iso()
            save_progress(data)
            checked_count = len(data["checked"])

        BUILDER.trigger()
        log(f"toggle {tid} -> {done} (共 {checked_count} 项已打勾)")
        self._send(200, {"ok": True, "id": tid, "done": done, "at": ts,
                         "checked": checked_count})


def main() -> None:
    log(f"plan-api 启动 {HOST}:{PORT}  tasks={len(PLAN_IDS)}  key={'set' if KEY_HASH else 'MISSING'}")
    BUILDER.start()
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
