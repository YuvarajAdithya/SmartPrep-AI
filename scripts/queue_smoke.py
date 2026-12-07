"""Requires a real Redis broker and running maintenance worker; never eager mode."""

from smartprep.tasks import ping

result = ping.delay()
assert result.get(timeout=30) == {"status": "ok", "stage": 1}
print("PASS: Redis -> Celery worker -> result backend")
