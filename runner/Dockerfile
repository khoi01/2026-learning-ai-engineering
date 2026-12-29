FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RUNNER_WORKDIR=/sandbox \
    RUNNER_UID=20000 \
    RUNNER_REQUIRE_ISOLATION=1

WORKDIR /opt/runner
COPY executor.py harness.py server.py healthcheck.py selfcheck.py ./
# The harness must be readable by the unprivileged sandbox user.
RUN chmod 755 /opt/runner && chmod 644 /opt/runner/*.py

# The supervisor starts as root only to switch each run to the sandbox user.
EXPOSE 8000
CMD ["python", "server.py"]
