import pytest
from infrastructure.repositories.json_file_repository import JsonFileRepository


@pytest.mark.asyncio
async def test_creates_file_if_not_exists(tmp_path):
    path = str(tmp_path / "analyses.json")
    repo = JsonFileRepository(file_path=path)

    import json
    from pathlib import Path
    content = json.loads(Path(path).read_text())
    assert content == []


@pytest.mark.asyncio
async def test_save_and_find(tmp_path, sample_analysis):
    repo = JsonFileRepository(file_path=str(tmp_path / "analyses.json"))

    await repo.save(sample_analysis)
    results = await repo.find_by_symbol("WINM26")

    assert len(results) == 1
    assert results[0]["symbol"] == "WINM26"
    assert results[0]["decision"] == "buy"


@pytest.mark.asyncio
async def test_find_filters_by_symbol(tmp_path, sample_analysis):
    repo = JsonFileRepository(file_path=str(tmp_path / "analyses.json"))

    await repo.save(sample_analysis)
    await repo.save({**sample_analysis, "symbol": "PETR4"})

    results = await repo.find_by_symbol("WINM26")
    assert all(r["symbol"] == "WINM26" for r in results)


@pytest.mark.asyncio
async def test_find_respects_limit(tmp_path, sample_analysis):
    repo = JsonFileRepository(file_path=str(tmp_path / "analyses.json"))

    for _ in range(5):
        await repo.save(sample_analysis)

    results = await repo.find_by_symbol("WINM26", limit=3)
    assert len(results) == 3
