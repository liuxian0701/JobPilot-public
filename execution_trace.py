"""Public execution events. Callers supply only known tool names and aggregate results."""
from contextlib import contextmanager
from threading import Lock


class ExecutionTrace:
    def __init__(self):
        self._events = []
        self._lock = Lock()

    def snapshot(self):
        with self._lock:
            return [dict(event) for event in self._events]

    @contextmanager
    def step(self, name):
        with self._lock:
            index = len(self._events)
            self._events.append({"tool": name, "status": "running", "summary": ""})

        def finish(summary, status="done"):
            with self._lock:
                self._events[index].update(status=status, summary=summary)

        try:
            yield finish
        except Exception:
            finish("执行失败", "failed")
            raise
