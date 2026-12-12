import asyncio
import json
import re

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from tests.serve import serve


def written_plan(block_ids=(1001, 1002), words=42):
    return {
        "piece": {"audience": "tired otter keepers", "offer": "a lantern subscription", "angle": "light brings otters home"},
        "sections": [{"block": block_id, "goal": "make the reader picture a calm harbor", "points": ["otters wander", "lanterns guide them"], "tone": "warm", "words": words} for block_id in block_ids],
    }


def asked_blocks(messages):
    return json.loads(re.search(r"The section ids, in the order of the sections above: (\[.*\])", messages[0]["content"]).group(1))


def page_answer(messages):
    return json.dumps(written_plan(asked_blocks(messages)))


class FakePlanner:
    def __init__(self, answer=page_answer, key="invented-key", hold=None):
        self.answer = answer
        self.hold = hold
        self.released = asyncio.Event()
        self.release_count = 0
        self.key = key
        self.requests = []
        self.in_flight = 0
        self.most_in_flight = 0
        self.app = Starlette(routes=[Route("/v1/chat/completions", self.complete, methods=["POST"])])

    async def complete(self, request):
        if request.headers.get("authorization") != f"Bearer {self.key}":
            return JSONResponse({"error": {"message": "bad key"}}, status_code=401)
        body = await request.json()
        self.requests.append(body)
        self.in_flight += 1
        self.most_in_flight = max(self.most_in_flight, self.in_flight)
        await asyncio.sleep(0.02)
        self.in_flight -= 1
        content = self.answer(body["messages"])
        if self.hold is not None:
            content = await self.held(body["messages"][0]["content"], content)
        return JSONResponse({
            "id": "invented",
            "object": "chat.completion",
            "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
        })

    async def held(self, prompt, content):
        held, release, times = self.hold
        if held in prompt:
            await self.released.wait()
        if release in prompt:
            self.release_count += 1
            if self.release_count == times:
                self.released.set()
        return content

    def __enter__(self):
        self.serving = serve(self.app)
        self.url = self.serving.__enter__() + "/v1"
        return self

    def __exit__(self, *exc):
        self.serving.__exit__(*exc)
