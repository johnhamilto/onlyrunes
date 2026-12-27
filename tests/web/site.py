"""The site as GitHub Pages serves it, without the network.

The page loads xterm.js and Pyodide from a CDN. Here the same versions come from the npm
registry once, and are answered from a local cache."""

from __future__ import annotations

import io
import mimetypes
import re
import tarfile
import threading
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parents[2]
CACHE = Path.home() / ".cache" / "onlyrunes-cdn"
#: what the page asks the CDN for -> the npm package that holds it, and where in it
CDN = {
    r"/npm/(xterm)@(5\.3\.0)/(.+)": "{0}-{1}/{2}",
    r"/npm/(xterm-addon-fit)@(0\.8\.0)/(.+)": "{0}-{1}/{2}",
    r"/(pyodide)/v(0\.26\.4)/full/(.+)": "{0}-{1}/{2}",
}


def cached(package: str, version: str) -> None:
    """Unpack an npm package into the cache, if it is not there yet."""
    target = CACHE / f"{package}-{version}"
    if target.exists():
        return
    url = f"https://registry.npmjs.org/{package}/-/{package}-{version}.tgz"
    with urllib.request.urlopen(url, timeout=120) as reply:
        packed = reply.read()
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        for member in archive.getmembers():
            if member.isfile() and member.name.startswith("package/"):
                path = target / member.name.removeprefix("package/")
                path.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                assert source is not None
                path.write_bytes(source.read())


def answer_cdn(route: Any) -> None:
    for pattern, place in CDN.items():
        found = re.search(pattern, route.request.url.split("?")[0])
        if found:
            cached(found[1], found[2])
            path = CACHE / place.format(*found.groups())
            if not path.exists():  # jsDelivr makes the .min files itself
                path = path.with_name(path.name.replace(".min.", "."))
            kind = (
                "application/wasm" if path.suffix == ".wasm" else mimetypes.guess_type(path.name)[0]
            )
            route.fulfill(
                body=path.read_bytes(),
                content_type=kind or "application/octet-stream",
                headers={"Access-Control-Allow-Origin": "*"},
            )
            return
    route.abort()  # the font: the page falls back to another one


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_args: Any) -> None:
        pass


@contextmanager
def served() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
