"""A small web server for this computer only."""

import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from . import landing, library, pipeline, render
from .brain import BrainError
from .fetch import FetchError

TYPES = {
    ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json",
    ".woff2": "font/woff2", ".txt": "text/plain",
}  # fmt: skip
jobs: dict[str, dict] = {}
one_at_a_time = threading.Lock()


def work(job: dict, url: str) -> None:
    job["note"] = "Waiting for the article before this one..."
    with one_at_a_time:
        try:
            digest = pipeline.run(url, say=lambda note: job.update(note=note))
            job["page"] = f"d/{digest['id']}.html"
        except (FetchError, BrainError) as err:
            job["error"] = str(err)
        except Exception as err:  # the page is waiting for an answer, whatever went wrong
            job["error"] = f"Something broke: {type(err).__name__}. Details are in the terminal."
            raise


class Handler(BaseHTTPRequestHandler):
    def reply(self, code: int, body: str | bytes, kind: str = "text/html") -> None:
        body = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, code: int, data: dict) -> None:
        self.reply(code, json.dumps(data), "application/json")

    def local(self) -> bool:
        """Refuse other sites' names for this address, so a web page can't reach your library."""
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("localhost", "127.0.0.1"):
            return True
        self.json(403, {"error": "Open marrow at http://localhost"})
        return False

    def do_GET(self) -> None:
        if not self.local():
            return
        path = unquote(urlsplit(self.path).path).lstrip("/") or "index.html"
        if path.startswith("api/jobs/"):
            job = jobs.get(path.removeprefix("api/jobs/"))
            return self.json(200, job) if job else self.json(404, {"error": "That job is gone. Try again."})
        if path in render.ASSETS:
            file = render.WEB / path
            return self.reply(200, file.read_bytes(), TYPES[file.suffix])
        if path == "sample.html":
            return self.reply(200, landing.sample_page())
        digests = library.load_all()
        if path == "index.html":
            return self.reply(200, landing.landing_page(len(digests), live=True))
        if path == "library.html":
            return self.reply(200, render.library_page(digests))
        if path == "recall.html":
            return self.reply(200, render.recall_page(digests))
        titles = {d["id"]: d["headline"] for d in digests}
        for digest in digests:
            if path == f"d/{digest['id']}.html":
                return self.reply(200, render.digest_page(digest, titles))
        self.reply(404, render.page("Not found", '<main class="list"><header><h1>That page isn\'t here</h1></header></main>', root="/"))

    def do_POST(self) -> None:
        if not self.local():
            return
        # Browsers won't let other sites send this header, so only marrow's own page can start work.
        if self.headers.get("X-Marrow") != "1":
            return self.json(403, {"error": "Not allowed."})
        size = int(self.headers.get("Content-Length") or 0)
        if self.path != "/api/digest" or not 0 < size < 10_000:
            return self.json(400, {"error": "Bad request."})
        try:
            url = json.loads(self.rfile.read(size))["url"].strip()
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.json(400, {"error": "Send a link."})
        job_id = uuid.uuid4().hex
        jobs[job_id] = {"note": "Starting..."}
        threading.Thread(target=work, args=(jobs[job_id], url), daemon=True).start()
        self.json(202, {"job": job_id})

    def log_message(self, *args) -> None:
        pass


def serve(port: int) -> None:
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"marrow is open at http://localhost:{port}  (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
