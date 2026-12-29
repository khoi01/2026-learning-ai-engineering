"""Verify sandbox isolation inside the runner container."""

import os

import executor

assert executor.isolated(), "Run this inside the runner container."

leftover = (
    "import os, time\n"
    "print(os.getuid())\n"
    "if os.fork() == 0:\n"
    "    os.setsid(); time.sleep(30)\n"
    "os.mkdir('locked'); os.chmod('locked', 0)\n"
)
result = executor.execute(leftover)
assert result["status"] == "ok", result
assert result["stdout"].strip() == str(executor.SANDBOX_UID), result
assert not executor._sandbox_processes_alive(), "Leftover process survived"
assert os.listdir(executor.WORKDIR) == [], "Leftover files survived"

checks = [
    ("x = bytearray(1024 ** 3)", "error"),
    ("open('/tmp/outside', 'w')", "error"),
    ("import socket; socket.create_connection(('1.1.1.1', 80), 2)", "error"),
    ("while True: pass", "timeout"),
    ("while True: print('spam' * 50)", "output_limit"),
]
for code, expected in checks:
    result = executor.execute(code, timeout=3)
    assert result["status"] == expected, (code, result)

print("Sandbox self-check passed.")
