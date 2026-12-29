"""Client for the isolated runner service."""

import json
from urllib import error, request

from flask import current_app


class RunnerUnavailable(Exception):
    pass


def execute_batch(jobs):
    """Run jobs in order. Returns one result per job, stopping after the first failure."""
    override = current_app.config.get("RUNNER_EXECUTOR")
    if override:
        results = []
        for job in jobs:
            results.append(override(**job))
            if results[-1]["status"] != "ok":
                break
        return results

    url = current_app.config["RUNNER_URL"].rstrip("/") + "/execute"
    req = request.Request(
        url, data=json.dumps({"jobs": jobs}).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        # Bypass any proxy settings; the runner is on a private network.
        opener = request.build_opener(request.ProxyHandler({}))
        with opener.open(req, timeout=120) as resp:
            return json.load(resp)["results"]
    except (error.URLError, OSError, ValueError, KeyError) as exc:
        current_app.logger.warning("Runner unavailable: %s", exc)
        raise RunnerUnavailable from exc


def execute(code, stdin="", files=None, helpers=None):
    job = {"code": code, "stdin": stdin, "mode": "live", "files": files or {}, "helpers": helpers or []}
    result = execute_batch([job])[0]
    result.pop("check_error", None)
    return result
