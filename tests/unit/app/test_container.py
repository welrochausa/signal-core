import pytest

from domain.exceptions import RepositoryNotFoundError


def test_build_use_case_raises_repository_not_found_for_unknown_repository():
    from app.container import build_use_case

    with pytest.raises(RepositoryNotFoundError, match="Unknown repository"):
        build_use_case(
            strategy="priceAction",
            processor="mock",
            source="mock",
            repository="definitelyNotARegisteredRepo",
        )
