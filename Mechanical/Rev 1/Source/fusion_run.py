"""Run a local Python operation in the open Fusion desktop session."""
import argparse
import json
from pathlib import Path
import urllib.request

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--read-only", action="store_true")
    args = parser.parse_args()
    path = args.script.resolve(strict=True)
    endpoint = "http://127.0.0.1:27182/mcp"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }

    def post(method, request_id=None, **params):
        payload = {"jsonrpc": "2.0", "method": method}
        if request_id is not None:
            payload.update(id=request_id, params=params)
        request = urllib.request.Request(endpoint, json.dumps(payload).encode(), headers)
        with urllib.request.urlopen(request, timeout=600) as response:
            return response.headers, response.read()

    protocol = "2025-03-26"
    reply, _ = post("initialize", 1, protocolVersion=protocol, capabilities={},
                    clientInfo={"name": "V6 Rev 1 Mechanical", "version": "1"})
    headers["MCP-Session-Id"] = reply["MCP-Session-Id"]
    headers["MCP-Protocol-Version"] = protocol
    post("notifications/initialized")
    code = f"import runpy\ndef run(context):\n    runpy.run_path({str(path)!r})['run'](context)"
    _, raw = post("tools/call", 2, name="fusion_mcp_execute",
                  arguments={"featureType": "script",
                             "object": {"script": code, "readOnly": args.read_only}})
    reply = json.loads(raw)
    if "error" in reply:
        raise RuntimeError(reply["error"])
    result = json.loads(reply["result"]["content"][0]["text"])
    print(result.get("message") or result.get("error") or result)
    return 0 if result.get("success") else 1

if __name__ == "__main__":
    raise SystemExit(main())
