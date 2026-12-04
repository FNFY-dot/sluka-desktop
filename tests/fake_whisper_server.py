"""A stand-in for whisper.cpp's server (whisper-server.exe), for the tests of audio subtitles (speech.py).

Run as the real one is (``--host``, ``--port``, ``-m``, ``-l``, ``-t``, ``-ng``, ``--vad``, ``-vm``; anything else: "error:
unknown argument" and an end, as whisper.cpp's own does).  Its "model" is a JSON file saying how it is to behave:

    {"answers": [...],     what /inference answers, in turn (the last again after): a line, or whisper.cpp's JSON
     "load_seconds": 0.0,  how long it takes to "load the model" before it listens
     "think": 0.0,         how long each answer takes
     "exit": 0,            end at once, with this code, after saying "say"
     "gpu_exit": 0}        end at once, with this code, when run without -ng (an NVIDIA engine with no card)

and it writes what it was started with and each request it had (its fields; the WAV's rate, channels and length) to
``<model>.log.jsonl``.  FAKE_WHISPER_NO_VAD=1: a whisper.cpp from before its server had a speech detector.
"""

from __future__ import annotations

import io
import json
import os
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VALUED = {"--host", "--port", "-m", "-l", "-t", "-vm"}
FLAGS = {"-ng", "--vad"}


def fields_of(body: bytes, boundary: bytes) -> tuple[dict, bytes]:
    fields, data = {}, b""
    for part in body.split(b"--" + boundary):
        if b"\r\n\r\n" not in part:
            continue
        head, _, value = part.partition(b"\r\n\r\n")
        if value.endswith(b"\r\n"):
            value = value[:-2]
        head = head.decode("utf-8", "replace")
        name = head.split('name="', 1)[1].split('"', 1)[0] if 'name="' in head else ""
        if 'filename="' in head:
            data = value
        elif name:
            fields[name] = value.decode("utf-8", "replace")
    return fields, data


def main() -> None:
    args = sys.argv[1:]
    opts, flags = {}, set()
    no_vad = os.environ.get("FAKE_WHISPER_NO_VAD") == "1"
    i = 0
    while i < len(args):
        arg = args[i]
        if no_vad and arg in ("--vad", "-vm"):
            print(f"error: unknown argument: {arg}", flush=True)
            print("usage: whisper-server [options]", flush=True)
            sys.exit(1)
        if arg in VALUED and i + 1 < len(args):
            opts[arg] = args[i + 1]
            i += 2
        elif arg in FLAGS:
            flags.add(arg)
            i += 1
        else:
            print(f"error: unknown argument: {arg}", flush=True)
            sys.exit(1)
    model = opts.get("-m", "")
    try:
        with open(model, encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, ValueError):
        print(f"whisper_init_from_file_with_params_no_state: failed to load model from '{model}'", flush=True)
        sys.exit(1)
    log_path = model + ".log.jsonl"
    lock = threading.Lock()

    def note(entry: dict) -> None:
        with lock, open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    note({"start": args, "cwd": os.getcwd()})
    if spec.get("exit"):
        print(spec.get("say", ""), flush=True)
        sys.exit(int(spec["exit"]))
    if spec.get("gpu_exit") and "-ng" not in flags:
        print("ggml_cuda_init: failed to initialize CUDA: no CUDA-capable device is detected", flush=True)
        sys.exit(int(spec["gpu_exit"]))
    if "-ng" not in flags and spec.get("card"):
        print("ggml_cuda_init: found 1 CUDA devices:", flush=True)
        print(f"  Device 0: {spec['card']}, compute capability {spec.get('cc', '7.5')}, VMM: yes", flush=True)
    print("whisper_init_from_file_with_params_no_state: loading model", flush=True)
    if "-ng" not in flags and spec.get("card"):
        print("whisper_backend_init_gpu: using CUDA0 backend", flush=True)
    else:
        print("whisper_backend_init_gpu: no GPU found", flush=True)
    time.sleep(float(spec.get("load_seconds") or 0))
    answers = spec.get("answers") or [{"text": ""}]
    count = {"n": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):  # noqa: N802
            body = b"<html>whisper.cpp server</html>"
            self.send_response(404)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length)
            kind = self.headers.get("Content-Type") or ""
            if self.path != "/inference" or "boundary=" not in kind:
                self.send_response(404)
                self.end_headers()
                return
            fields, data = fields_of(body, kind.split("boundary=", 1)[1].encode())
            try:
                w = wave.open(io.BytesIO(data))
                heard = {"rate": w.getframerate(), "channels": w.getnchannels(), "width": w.getsampwidth(),
                         "seconds": round(w.getnframes() / max(1, w.getframerate()), 3)}
            except (wave.Error, EOFError) as err:
                heard = {"error": str(err)}
            with lock:
                n = count["n"]
                count["n"] += 1
            note({"fields": fields, **heard, "n": n})
            time.sleep(float(spec.get("think") or 0))
            answer = answers[n] if n < len(answers) else answers[-1]
            if isinstance(answer, str):
                answer = {"text": answer, "segments": [{"id": 0, "text": answer, "no_speech_prob": 0.02, "avg_logprob": -0.2}]}
            out = json.dumps(answer, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    server = ThreadingHTTPServer((opts.get("--host", "127.0.0.1"), int(opts.get("--port", "8080"))), Handler)
    print(f"whisper server listening at http://{server.server_address[0]}:{server.server_address[1]}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
