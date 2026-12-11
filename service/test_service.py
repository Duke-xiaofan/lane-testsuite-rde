#!/usr/bin/env python3
"""简单的测试服务，用于验证 Pod 的公网暴露与负载均衡。

设计目标：
- 零第三方依赖，仅使用 Python 标准库（契合 alpine python 基础镜像）。
- 监听 0.0.0.0，端口由环境变量 PORT 控制（默认 8080）。
- 便于排查公网暴露链路：返回容器/Pod 身份信息、请求头、来源 IP 等。

路由：
- GET  /           返回基础信息（hostname / pod ip / 时间 / 版本）
- GET  /healthz    健康检查，返回 200（供 K8s liveness/readiness 探针使用）
- GET  /echo       原样回显方法、路径、查询参数、请求头、客户端地址
- 其他路径         返回 404 JSON

环境变量：
- PORT             监听端口，默认 8080
- SERVICE_VERSION  返回给调用方的版本标识，默认 "v1"
"""

import json
import os
import signal
import socket
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DEFAULT_PORT = 8080
SERVICE_NAME = "lane-testsuite-test-service"
SERVICE_VERSION = os.environ.get("SERVICE_VERSION", "v1")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def local_ip() -> str:
    """尽力获取本机在容器网络中的 IP（不产生实际流量）。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


class TestServiceHandler(BaseHTTPRequestHandler):
    server_version = f"{SERVICE_NAME}/{SERVICE_VERSION}"
    protocol_version = "HTTP/1.1"

    # ---- 内部工具 ----

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _base_payload(self) -> dict:
        return {
            "service": SERVICE_NAME,
            "version": SERVICE_VERSION,
            "hostname": socket.gethostname(),
            "server_ip": local_ip(),
            "server_time": now_iso(),
        }

    # ---- 路由 ----

    def do_GET(self) -> None:  # noqa: N802 (标准库约定)
        path = urlparse(self.path).path
        if path == "/":
            self._send_json(
                200,
                {
                    **self._base_payload(),
                    "message": "hello from lane-testsuite test service",
                    "endpoints": ["/", "/healthz", "/echo"],
                },
            )
        elif path in ("/healthz", "/health"):
            self._send_json(200, {"status": "ok", "server_time": now_iso()})
        elif path == "/echo":
            self._send_json(
                200,
                {
                    **self._base_payload(),
                    "client_addr": f"{self.client_address[0]}:{self.client_address[1]}",
                    "method": self.command,
                    "path": self.path,
                    "headers": {k: v for k, v in self.headers.items()},
                },
            )
        else:
            self._send_json(404, {"error": "not found", "path": path})

    def do_HEAD(self) -> None:  # noqa: N802
        self.do_GET()

    # ---- 日志 ----

    def log_message(self, fmt: str, *args) -> None:
        sys.stdout.write(
            f"[{now_iso()}] {self.client_address[0]} {fmt % args}\n"
        )
        sys.stdout.flush()


def main() -> int:
    try:
        port = int(os.environ.get("PORT", DEFAULT_PORT))
    except ValueError:
        print(f"invalid PORT env, fallback to {DEFAULT_PORT}", file=sys.stderr)
        port = DEFAULT_PORT

    httpd = ThreadingHTTPServer(("0.0.0.0", port), TestServiceHandler)

    def _shutdown(signum, _frame):
        print(f"received signal {signum}, shutting down...", flush=True)
        # 在独立线程中触发关闭，避免与 serve_forever 互锁
        import threading

        threading.Thread(target=httpd.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    print(f"{SERVICE_NAME} {SERVICE_VERSION} listening on 0.0.0.0:{port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
