"""Общий вывод однострочной диагностики CLI, без изменения полезной нагрузки."""
from __future__ import annotations

import argparse
from typing import NoReturn

from v8unpack_agent._safe_paths import sanitize_diagnostic


def diagnostic_line(value: object) -> str:
    return " ".join(sanitize_diagnostic(value).splitlines())


class DiagnosticParser(argparse.ArgumentParser):
    """Сохранить usage и код 2, обезличить значения из сообщения argparse."""

    def error(self, message: str) -> NoReturn:
        super().error(diagnostic_line(message))
