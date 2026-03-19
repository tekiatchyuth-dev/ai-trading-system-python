"""
FastAPI route definitions.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
from core_engine import CoreAnalysisEngine
from scanner import MarketScanner
from scanner.market_scanner import NIFTY50_SYMBOLS, BANKNIFTY_SYMBOLS, SYMBOL_NAMES
from brokers import MockBroker
from brokers.base import BrokerInterface
from config import CONFIG
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

# ── Broker factory (swap via config.yaml → broker.active) ────────────────────

def _get_broker() -> BrokerInterface:
    active = CONFIG["broker"]["active"]
    if active == "zerodha":
        from brokers.zerodha_broker import ZerodhaBroker
        return ZerodhaBroker()
    elif active == "angelone":
        from brokers.angelone_broker import AngelOneBroker
        return AngelOneBroker()
    else:
        return MockBroker()


_broker = _get_broker()
_engine = CoreAnalysisEngine(_broker)
_scanner = MarketScanner(_broker)


# ── Request/Response Models ───────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    symbol: str = Field(..., description="NSE symbol (e.g., RELIANCE, NIFTY)")
    timeframe: str = Field("15m", description="Candle timeframe")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/symbols", summary="Get tradable symbols")
def get_symbols():
    """Returns all tradable symbols organized by universe."""
    symbols = []
    for sym in NIFTY50_SYMBOLS:
        symbols.append({"symbol": sym, "name": SYMBOL_NAMES.get(sym, sym), "universe": "NIFTY50"})
    for sym in BANKNIFTY_SYMBOLS:
        if sym not in NIFTY50_SYMBOLS:
            symbols.append({"symbol": sym, "name": SYMBOL_NAMES.get(sym, sym), "universe": "BANKNIFTY"})
    for sym in ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"]:
        symbols.append({"symbol": sym, "name": SYMBOL_NAMES.get(sym, sym), "universe": "INDEX"})
    return {"symbols": symbols, "total": len(symbols)}


@router.post("/analyze", summary="Analyze a symbol")
def analyze_symbol(body: AnalyzeRequest):
    """
    Runs the full multi-agent analysis pipeline for a single symbol.
    Returns CALL / PUT / NO_TRADE with detailed agent breakdown.
    """
    try:
        report = _engine.analyze(body.symbol.upper(), body.timeframe)
        return report.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Analysis failed for {body.symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.get("/scan", summary="Run market scanner")
def run_scan(
    universe: str = Query("NIFTY50", enum=["NIFTY50", "BANKNIFTY", "ALL"]),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Scans the entire market universe and returns ranked opportunities.
    Symbols are analyzed concurrently via thread pool.
    """
    try:
        return _scanner.scan(universe=universe, top_n=limit)
    except Exception as e:
        logger.error(f"Scanner failed: {e}")
        raise HTTPException(status_code=500, detail=f"Scanner failed: {str(e)}")


@router.get("/healthz", summary="Health check")
def health_check():
    return {"status": "ok", "broker": CONFIG["broker"]["active"], "llm": CONFIG["llm"]["active"]}
