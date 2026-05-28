from domain.strategies.base_strategy import BaseStrategy


class ScalpingStrategy(BaseStrategy):
    name = "scalping"

    def get_prompt(self) -> str:
        with open("prompts/scalping_prompt.txt", "r") as f:
            return f.read()

    def format_message(self, analysis: dict) -> str:
        return (
            f"⚡ *{analysis.get('symbol')} · {analysis.get('timeframe')}* [SCALP]\n"
            f"Trend: {analysis.get('trend')}  |  Decision: *{analysis.get('decision')}*\n\n"
            f"Entry:  {analysis.get('entryPrice')}\n"
            f"Stop:   {analysis.get('stopLoss')}\n"
            f"TP1:    {analysis.get('takeProfit1')}\n\n"
            f"Confidence: {analysis.get('confidence')}%\n"
            f"Reason: {analysis.get('reason')}"
        )
