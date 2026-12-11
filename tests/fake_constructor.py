import socket
import threading
import time

import uvicorn
from mcp.server.mcpserver import MCPServer
from starlette.responses import JSONResponse


class FakeConstructor:
    def __init__(self, records, page_size, token):
        self.records = records
        self.page_size = page_size
        self.token = token
        self.calls = []
        server = MCPServer("fake-constructor")
        server.tool(name="dataset.records")(self.dataset_records)
        self.app = self.require_token(server.streamable_http_app())

    def dataset_records(self, cursor: int | None = None, limit: int = 100) -> dict:
        self.calls.append({"cursor": cursor, "limit": limit})
        start = cursor or 0
        end = start + min(limit, self.page_size)
        return {"records": self.records[start:end], "nextCursor": end if end < len(self.records) else None}

    def require_token(self, app):
        async def guarded(scope, receive, send):
            if scope["type"] == "http":
                headers = dict(scope["headers"])
                if headers.get(b"authorization") != f"Bearer {self.token}".encode():
                    await JSONResponse({"error": "unauthorized"}, status_code=401)(scope, receive, send)
                    return
            await app(scope, receive, send)

        return guarded

    def __enter__(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        self.server = uvicorn.Server(uvicorn.Config(self.app, host="127.0.0.1", port=port, log_level="error"))
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        while not self.server.started:
            time.sleep(0.01)
        self.url = f"http://127.0.0.1:{port}/mcp"
        return self

    def __exit__(self, *exc):
        self.server.should_exit = True
        self.thread.join()
