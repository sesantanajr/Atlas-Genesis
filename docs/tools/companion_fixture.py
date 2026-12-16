"""Synthetic browser test bridge. Passes HTTP messages to WSGI over local pipes."""
from __future__ import annotations

import base64
import io
import json
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from atlas_lab.private import Companion
from examples.monitor_lab import SimulatedFleet, start


def request(app, row):
    url = urlsplit(row["url"])
    headers = row["headers"]
    raw = row["body"].encode()
    env = dict(REMOTE_ADDR="127.0.0.1", HTTP_HOST=url.netloc, PATH_INFO=url.path,
               QUERY_STRING=url.query, REQUEST_METHOD=row["method"],
               HTTP_ORIGIN=headers.get("origin"), HTTP_COOKIE=headers.get("cookie", ""),
               HTTP_X_ATLAS_CSRF=headers.get("x-atlas-csrf"), CONTENT_TYPE=headers.get("content-type"),
               CONTENT_LENGTH=str(len(raw)))
    env["wsgi.input"] = io.BytesIO(raw)
    response = []
    data = app(env, lambda status, items: response.extend([int(status[:3]), dict(items)]))
    return dict(status=response[0], headers=response[1], body=base64.b64encode(data[0]).decode())


def main():
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / "synthetic.db"
        fleet = SimulatedFleet()
        lab, port = start(db, fleet, 0)
        companion = Companion(db, "atlas.test.ts.net", "synthetic-phone", [1])
        try:
            print(json.dumps(dict(url=f"http://127.0.0.1:{port}/", code=companion.pair())), flush=True)
            for line in sys.stdin:
                row = json.loads(line)
                if "url" in row:
                    answer = request(companion, row)
                elif row.get("restart"):
                    lab.stop()
                    lab, port = start(db, fleet, port)
                    answer = {}
                else:
                    fleet.advance(lab)
                    answer = dict(step=fleet.step)
                print(json.dumps(answer), flush=True)
        finally:
            companion.revoke()
            lab.stop()


if __name__ == "__main__":
    main()
