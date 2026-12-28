#!/usr/bin/env python3
"""A pretend GPT on this PC, so the real Codex can be run without an account and without using any allowance.

It answers Codex's requests with a script: a list of turns, each a list of replies. A reply is {"say": text} or
{"call": name, "input": text or dict}. Every request Codex sends is kept, so a test can see what GPT would have seen.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Fake:
    def __init__(self, replies):
        self.replies, self.requests, self.n = list(replies), [], 0
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(404)
                self.end_headers()

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("content-length") or 0))
                if self.headers.get("content-encoding") == "zstd":
                    self.send_response(415)
                    return self.end_headers()
                fake.requests.append(json.loads(body or b"{}"))
                reply = fake.replies.pop(0) if fake.replies else {"say": "Done."}
                fake.n += 1
                self.send_response(200)
                self.send_header("content-type", "text/event-stream")
                for name, value in reply.get("headers", {}).items():      # the plan's limits, as OpenAI sends them
                    self.send_header(name, value)
                self.end_headers()
                for event in fake.events(reply):
                    self.wfile.write(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode())

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def events(self, reply):
        rid = f"resp_{self.n}"
        yield {"type": "response.created", "response": {"id": rid}}
        if "say" in reply:
            item = {"type": "message", "role": "assistant", "id": f"msg_{self.n}", "content": [{"type": "output_text", "text": reply["say"]}]}
        elif isinstance(reply.get("input"), str):
            item = {"type": "custom_tool_call", "id": f"ctc_{self.n}", "call_id": f"call_{self.n}", "name": reply["call"], "input": reply["input"]}
        else:
            item = {"type": "function_call", "id": f"fc_{self.n}", "call_id": f"call_{self.n}", "name": reply["call"], "arguments": json.dumps(reply.get("input") or {}),
                    **({"namespace": reply["namespace"]} if "namespace" in reply else {})}
        yield {"type": "response.output_item.done", "output_index": 0, "item": item}
        size = reply.get("size", 5000)
        yield {"type": "response.completed", "response": {"id": rid, "usage": {
            "input_tokens": size, "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 50,
            "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": size + 50}}}

    def close(self):
        self.server.shutdown()
