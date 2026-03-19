"""
Market Scanner Agent.
Loops through a universe of symbols, runs the core engine on each,
and returns ranked opportunities sorted by confidence.
"""
import asyncio
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from core_engine import CoreAnalysisEngine, AnalysisReport
from brokers.base import BrokerInterface
from utils.logger import get_logger
from config import CONFIG

logger = get_logger(__name__)

NIFTY50_SYMBOLS = [
    "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "HINDUNILVR", "ITC",
    "SBIN", "BHARTIARTL", "KOTAKBANK", "LT", "AXISBANK", "ASIANPAINT", "MARUTI",
    "SUNPHARMA", "TITAN", "ULTRACEMCO", "WIPRO", "NESTLEIND", "POWERGRID",
    "TECHM", "NTPC", "HCLTECH", "BAJFINANCE", "BAJAJFINSV", "ONGC", "COALINDIA",
    "JSWSTEEL", "TATASTEEL", "ADANIENT", "ADANIPORTS", "DIVISLAB", "DRREDDY",
    "EICHERMOT", "GRASIM", "HDFCLIFE", "HEROMOTOCO", "HINDALCO", "INDUSINDBK",
    "M_M", "SBILIFE", "SHRIRAMFIN", "TATACONSUM", "TATAMOTORS", "TRENT",
    "VEDL", "CIPLA", "APOLLOHOSP", "BPCL", "BRITANNIA",
]

BANKNIFTY_SYMBOLS = [
    "HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "SBIN", "INDUSINDBK",
    "BANKBARODA", "FEDERALBNK", "IDFCFIRSTB", "PNB", "CANBK", "BAJFINANCE",
]

SYMBOL_NAMES = {
    "RELIANCE": "Reliance Industries", "TCS": "Tata Consultancy Services",
    "HDFCBANK": "HDFC Bank", "INFY": "Infosys", "ICICIBANK": "ICICI Bank",
    "HINDUNILVR": "Hindustan Unilever", "ITC": "ITC Limited", "SBIN": "State Bank of India",
    "BHARTIARTL": "Bharti Airtel", "KOTAKBANK": "Kotak Mahindra Bank",
    "LT": "Larsen & Toubro", "AXISBANK": "Axis Bank", "ASIANPAINT": "Asian Paints",
    "MARUTI": "Maruti Suzuki", "SUNPHARMA": "Sun Pharmaceutical",
    "TITAN": "Titan Company", "ULTRACEMCO": "UltraTech Cement", "WIPRO": "Wipro",
    "NESTLEIND": "Nestle India", "POWERGRID": "Power Grid Corp",
    "TECHM": "Tech Mahindra", "NTPC": "NTPC Limited", "HCLTECH": "HCL Technologies",
    "BAJFINANCE": "Bajaj Finance", "BAJAJFINSV": "Bajaj Finserv",
    "ONGC": "Oil & Natural Gas Corp", "COALINDIA": "Coal India", "JSWSTEEL": "JSW Steel",
    "TATASTEEL": "Tata Steel", "ADANIENT": "Adani Enterprises",
    "ADANIPORTS": "Adani Ports", "DIVISLAB": "Divi's Laboratories",
    "DRREDDY": "Dr. Reddy's Laboratories", "EICHERMOT": "Eicher Motors",
    "GRASIM": "Grasim Industries", "HDFCLIFE": "HDFC Life Insurance",
    "HEROMOTOCO": "Hero MotoCorp", "HINDALCO": "Hindalco Industries",
    "INDUSINDBK": "IndusInd Bank", "M_M": "Mahindra & Mahindra",
    "SBILIFE": "SBI Life Insurance", "SHRIRAMFIN": "Shriram Finance",
    "TATACONSUM": "Tata Consumer Products", "TATAMOTORS": "Tata Motors",
    "TRENT": "Trent Limited", "VEDL": "Vedanta Limited", "CIPLA": "Cipla",
    "APOLLOHOSP": "Apollo Hospitals", "BPCL": "BPCL", "BRITANNIA": "Britannia Industries",
    "BANKBARODA": "Bank of Baroda", "FEDERALBNK": "Federal Bank",
    "IDFCFIRSTB": "IDFC First Bank", "PNB": "Punjab National Bank",
    "CANBK": "Canara Bank", "NIFTY": "NIFTY 50 Index", "BANKNIFTY": "BANK NIFTY Index",
}


@dataclass
class ScanResult:
    symbol: str
    name: str
    final_signal: str
    confidence: float
    ltp: float
    change: float
    change_percent: float
    stop_loss: float
    target: float
    risk_reward: float
    top_reason: str

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "name": self.name,
            "finalSignal": self.final_signal,
            "confidence": round(self.confidence, 4),
            "ltp": self.ltp,
            "change": self.change,
            "changePercent": self.change_percent,
            "stopLoss": self.stop_loss,
            "target": self.target,
            "riskReward": self.risk_reward,
            "topReason": self.top_reason,
        }


class MarketScanner:
    """
    Market Scanner Agent.
    Loops through a symbol universe and returns ranked opportunities.
    """

    def __init__(self, broker: BrokerInterface):
        self.broker = broker
        self.engine = CoreAnalysisEngine(broker)
        cfg = CONFIG.get("scanner", {})
        self.batch_size = cfg.get("batch_size", 6)
        self.timeframe = cfg.get("timeframe", "15m")
        self.min_confidence = cfg.get("min_confidence_threshold", 0.40)

    def _get_universe(self, universe: str) -> list[str]:
        if universe == "NIFTY50":
            return NIFTY50_SYMBOLS
        elif universe == "BANKNIFTY":
            return BANKNIFTY_SYMBOLS
        else:
            return NIFTY50_SYMBOLS[:30]  # ALL = top 30 for speed

    def _scan_symbol(self, symbol: str) -> AnalysisReport | None:
        try:
            return self.engine.analyze(symbol, self.timeframe)
        except Exception as e:
            logger.warning(f"Scanner: Failed on {symbol}: {e}")
            return None

    def _report_to_scan_result(self, report: AnalysisReport) -> ScanResult:
        return ScanResult(
            symbol=report.symbol,
            name=SYMBOL_NAMES.get(report.symbol, report.symbol),
            final_signal=report.final_signal,
            confidence=report.confidence,
            ltp=report.market_data["ltp"],
            change=report.market_data["change"],
            change_percent=report.market_data["changePercent"],
            stop_loss=report.stop_loss,
            target=report.target,
            risk_reward=report.risk_reward,
            top_reason=report.reasoning[:120] + "...",
        )

    def scan(self, universe: str = "NIFTY50", top_n: int = 20) -> dict:
        """
        Scan the market universe and return ranked opportunities.
        Uses thread pool for concurrent processing.
        """
        symbols = self._get_universe(universe)
        max_symbols = CONFIG["scanner"].get("max_symbols", 30)
        symbols = symbols[:max_symbols]

        logger.info(f"Starting scan: {universe} ({len(symbols)} symbols)")
        reports: list[AnalysisReport] = []

        with ThreadPoolExecutor(max_workers=self.batch_size) as executor:
            futures = {executor.submit(self._scan_symbol, sym): sym for sym in symbols}
            for future in as_completed(futures):
                result = future.result()
                if result:
                    reports.append(result)

        opportunities = sorted(
            [self._report_to_scan_result(r) for r in reports if r.final_signal != "NO_TRADE"],
            key=lambda x: x.confidence,
            reverse=True,
        )[:top_n]

        logger.info(f"Scan complete. {len(opportunities)} opportunities from {len(reports)} scanned.")

        return {
            "opportunities": [o.to_dict() for o in opportunities],
            "scannedCount": len(reports),
            "universe": universe,
            "timestamp": datetime.now().isoformat(),
        }
