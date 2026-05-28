import pytest
from unittest.mock import AsyncMock

from application.services.analysis_service import AnalysisService
from application.services.notification_service import NotificationService
from application.use_cases.send_signal import SendSignalUseCase
from domain.exceptions import RepositoryError
from domain.strategies.price_action_strategy import PriceActionStrategy


@pytest.mark.asyncio
async def test_execute_raises_repository_error_when_no_records():
    analysis_service = AsyncMock(spec=AnalysisService)
    analysis_service.get_recent = AsyncMock(return_value=[])
    notification_service = NotificationService({})
    use_case = SendSignalUseCase(
        analysis_service=analysis_service,
        notification_service=notification_service,
        strategy=PriceActionStrategy(),
    )

    with pytest.raises(RepositoryError, match="No saved analysis found for XYZ"):
        await use_case.execute("XYZ", channels=["telegram"])
