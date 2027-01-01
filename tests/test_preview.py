import json
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

from benchmarks.preview import server


def test_local_api_and_report():
    with server(0) as app:
        worker = Thread(target=app.serve_forever, daemon=True)
        worker.start()
        try:

            def call(method, path, body=None, extra=None):
                client = HTTPConnection("127.0.0.1", app.server_port, timeout=3)
                try:
                    client.request(
                        method, path, body, {"Content-Type": "application/json", **(extra or {})}
                    )
                    response = client.getresponse()
                    return response.status, response.read()
                finally:
                    client.close()

            assert call("GET", "/") == (200, Path("docs/results/explorer.html").read_bytes())
            assert call("GET", "/STATUS.md")[0] == 404
            request = {"request": "Prepare a meeting with Rahul"}
            code, payload = call("POST", "/v1/ask", json.dumps(request))
            assert code == 200 and json.loads(payload)["action"] == "ask"
            code, payload = call("POST", "/v1/ask", json.dumps(dict(request, reply="Jain")))
            assert code == 200 and json.loads(payload)["target"] == "Rahul Jain"
            for extra in (
                {"grants": ["send"]},
                {"request": 1},
                {"reply": "x" * 129},
                {"router": "hybrid"},
            ):
                assert call("POST", "/v1/ask", json.dumps(dict(request, **extra)))[0] == 400
            req = json.loads(Path("examples/meeting.json").read_text())
            body = json.dumps({"request": req})
            code, payload = call("POST", "/v1/analyze", body)
            assert code == 200 and json.loads(payload)["choice"]["decision"] == "lookup"
            for invalid in ("{}", '{"request":[]}', "x" * 17000):
                assert call("POST", "/v1/analyze", invalid)[0] == 400
            assert call("POST", "/v1/analyze", body, {"Origin": "https://example.org"})[0] == 404
        finally:
            app.shutdown()
            worker.join()
