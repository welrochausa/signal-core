# v4 — Analysis Repositories

**Goal:** Implement `AnalysisRepositoryInterface` for MongoDB, MySQL/PostgreSQL, and a JSON file fallback. The application layer must never know which storage backend is active.

**Depends on:** v1 (interface)

---

## 4.1 Install Dependencies

```
motor==3.*              # async MongoDB driver
asyncpg==0.29.*         # async PostgreSQL driver
sqlalchemy[asyncio]==2.*
```

---

## 4.2 MongoDB Repository

### `infrastructure/repositories/mongodb_analysis_repository.py`

Best choice for analysis documents — flexible schema, no migrations needed.

```python
from motor.motor_asyncio import AsyncIOMotorCollection
from domain.interfaces.analysis_repository import AnalysisRepositoryInterface

class MongodbAnalysisRepository(AnalysisRepositoryInterface):
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._collection = collection

    async def save(self, data: dict) -> None:
        await self._collection.insert_one({**data})

    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]:
        cursor = self._collection.find(
            {"symbol": symbol},
            sort=[("createdAt", -1)],
            limit=limit,
        )
        results = await cursor.to_list(length=limit)
        for doc in results:
            doc.pop("_id", None)  # strip ObjectId before returning
        return results
```

**Collection:** `chart_analyses`
**Index:** `{ symbol: 1, createdAt: -1 }`

---

## 4.3 MySQL / PostgreSQL Repository

### `infrastructure/repositories/mysql_analysis_repository.py`

Use SQLAlchemy async for portability between MySQL and PostgreSQL.

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from domain.interfaces.analysis_repository import AnalysisRepositoryInterface
import json

class SqlAnalysisRepository(AnalysisRepositoryInterface):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, data: dict) -> None:
        await self._session.execute(
            text("""
                INSERT INTO analyses
                  (symbol, timeframe, strategy, trend, decision,
                   entry_price, stop_loss, take_profit1, take_profit2, take_profit3,
                   confidence, reason, risk_level, created_at, raw_json)
                VALUES
                  (:symbol, :timeframe, :strategy, :trend, :decision,
                   :entryPrice, :stopLoss, :takeProfit1, :takeProfit2, :takeProfit3,
                   :confidence, :reason, :riskLevel, :createdAt, :raw)
            """),
            {**data, "raw": json.dumps(data)},
        )
        await self._session.commit()

    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]:
        result = await self._session.execute(
            text("SELECT raw_json FROM analyses WHERE symbol = :symbol ORDER BY created_at DESC LIMIT :limit"),
            {"symbol": symbol, "limit": limit},
        )
        return [json.loads(row.raw_json) for row in result]
```

**Migration (SQL):**

```sql
CREATE TABLE analyses (
    id            BIGINT AUTO_INCREMENT PRIMARY KEY,
    symbol        VARCHAR(20)  NOT NULL,
    timeframe     VARCHAR(10)  NOT NULL,
    strategy      VARCHAR(50)  NOT NULL,
    trend         VARCHAR(20)  NOT NULL,
    decision      VARCHAR(20)  NOT NULL,
    entry_price   DECIMAL(18,4),
    stop_loss     DECIMAL(18,4),
    take_profit1  DECIMAL(18,4),
    take_profit2  DECIMAL(18,4),
    take_profit3  DECIMAL(18,4),
    confidence    TINYINT      NOT NULL,
    reason        TEXT,
    risk_level    VARCHAR(20),
    created_at    DATETIME     NOT NULL,
    raw_json      JSON,
    INDEX idx_symbol_date (symbol, created_at DESC)
);
```

---

## 4.4 JSON File Repository (dev only)

### `infrastructure/repositories/json_file_repository.py`

```python
import json
from pathlib import Path
from domain.interfaces.analysis_repository import AnalysisRepositoryInterface

class JsonFileRepository(AnalysisRepositoryInterface):
    def __init__(self, file_path: str = "storage/analyses.json") -> None:
        self._path = Path(file_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.write_text("[]")

    async def save(self, data: dict) -> None:
        records = json.loads(self._path.read_text())
        records.append(data)
        self._path.write_text(json.dumps(records, indent=2, default=str))

    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]:
        records = json.loads(self._path.read_text())
        filtered = [r for r in records if r.get("symbol") == symbol]
        return filtered[-limit:]
```

> ⚠️ For local development only. Do **not** use in production.

---

## 4.5 Repository Registration

```python
# MongoDB (default)
from motor.motor_asyncio import AsyncIOMotorClient

client = AsyncIOMotorClient(config.MONGODB_URI)
db = client[config.MONGODB_DB]

REPOSITORIES: dict[str, AnalysisRepositoryInterface] = {
    "mongodb": MongodbAnalysisRepository(db["chart_analyses"]),
    "sql":     SqlAnalysisRepository(session),
    "json":    JsonFileRepository(),
}
```

---

## Acceptance Criteria

- [ ] `MongodbAnalysisRepository.save()` inserts without `_id` key leaking to callers.
- [ ] `SqlAnalysisRepository` works against both MySQL 8+ and PostgreSQL 15+.
- [ ] `JsonFileRepository` creates the file if it does not exist.
- [ ] All `save()` and `find_by_symbol()` are `async`.
- [ ] Switching repository requires only a change in `app/container.py`.
