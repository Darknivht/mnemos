"""Logging foundation tests (RULES §5, NFR-004/010)."""

from __future__ import annotations

import json
import logging

from mnemos.logging import JsonFormatter, request_id_var


def _record(msg: str) -> logging.LogRecord:
    return logging.LogRecord("mnemos.test", logging.INFO, __file__, 1, msg, (), None)


class TestJsonFormatter:
    def test_emits_valid_json_with_core_fields(self) -> None:
        token = request_id_var.set("rid-123")
        try:
            line = JsonFormatter().format(_record("hello"))
        finally:
            request_id_var.reset(token)
        payload = json.loads(line)
        assert payload["message"] == "hello"
        assert payload["level"] == "INFO"
        assert payload["request_id"] == "rid-123"
        assert "ts" in payload

    def test_structured_extras_included(self) -> None:
        record = _record("request done")
        record.ctx = {"status": 200, "duration_ms": 1.5}  # type: ignore[attr-defined]
        payload = json.loads(JsonFormatter().format(record))
        assert payload["ctx"] == {"status": 200, "duration_ms": 1.5}
