"""Regression: httpx request logs must not leak provider keys in URLs (NFR-004)."""

from __future__ import annotations

import logging

import pytest

from mnemos.logging import setup_logging


class TestHttpxLogSuppression:
    def test_httpx_loggers_at_warning_after_setup(self) -> None:
        setup_logging("INFO")
        assert logging.getLogger("httpx").level == logging.WARNING
        assert logging.getLogger("httpx2").level == logging.WARNING

    def test_httpx_info_url_not_emitted(self, caplog: pytest.LogCaptureFixture) -> None:
        setup_logging("INFO")
        with caplog.at_level(logging.INFO):
            logging.getLogger("httpx").info(
                "HTTP Request: POST https://example.com/chat/completions?key=SECRET123"
            )
        assert "SECRET123" not in caplog.text
