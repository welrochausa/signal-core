from __future__ import annotations
import json
import logging
from pathlib import Path

from domain.interfaces.analysis_repository import AnalysisRepositoryInterface
from domain.exceptions import RepositoryError

logger = logging.getLogger(__name__)


class JsonFileRepository(AnalysisRepositoryInterface):
    """Development-only file-based repository. Do not use in production."""

    def __init__(self, file_path: str = "storage/analyses.json") -> None:
        self._path = Path(file_path)
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            if not self._path.exists():
                self._path.write_text("[]")
        except OSError as exc:
            raise RepositoryError(f"Cannot initialize JSON repository: {exc}") from exc

    async def save(self, data: dict) -> None:
        try:
            records = json.loads(self._path.read_text())
            records.append(data)
            self._path.write_text(json.dumps(records, indent=2, default=str))
        except Exception as exc:
            raise RepositoryError("Failed to save analysis to JSON file") from exc

    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]:
        try:
            records = json.loads(self._path.read_text())
            filtered = [r for r in records if r.get("symbol") == symbol]
            return filtered[-limit:]
        except Exception as exc:
            logger.error(
                "JSON repository query failed",
                extra={"symbol": symbol, "error": str(exc)},
            )
            raise RepositoryError(f"Failed to read analyses for {symbol}") from exc
