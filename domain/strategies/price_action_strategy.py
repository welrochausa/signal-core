from domain.strategies.base_strategy import BaseStrategy


class PriceActionStrategy(BaseStrategy):
    name = "priceAction"

    def get_prompt(self) -> str:
        with open("prompts/price_action_prompt.txt", "r") as f:
            return f.read()

    def format_message(self, analysis: dict) -> str:
        return (
            f"📊 *{analysis.get('symbol')} · {analysis.get('timeframe')}*\n"
            f"Strategy: {analysis.get('strategy')}\n"
            f"Trend: {analysis.get('trend')}  |  Decision: *{analysis.get('decision')}*\n\n"
            f"Entry:  {analysis.get('entryPrice')}\n"
            f"Stop:   {analysis.get('stopLoss')}\n"
            f"TP1:    {analysis.get('takeProfit1')}\n"
            f"TP2:    {analysis.get('takeProfit2')}\n"
            f"TP3:    {analysis.get('takeProfit3')}\n\n"
            f"Confidence: {analysis.get('confidence')}%\n"
            f"Reason: {analysis.get('reason')}"
        )
