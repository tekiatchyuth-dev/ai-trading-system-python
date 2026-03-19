"""
CLI entry point for the Multi-Agent AI Trading System.

Usage:
    python main.py analyze RELIANCE
    python main.py scan NIFTY50
    python main.py server          # Start FastAPI server
    python main.py ui              # Start Streamlit UI
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json
import argparse
from config import CONFIG
from utils.logger import get_logger

logger = get_logger("main")


def cmd_analyze(symbol: str, timeframe: str):
    from brokers import MockBroker
    from core_engine import CoreAnalysisEngine
    broker = MockBroker()
    engine = CoreAnalysisEngine(broker)
    print(f"\nAnalyzing {symbol} ({timeframe}) ...\n")
    report = engine.analyze(symbol, timeframe)
    data = report.to_dict()
    sig = data["finalSignal"]
    conf = data["confidence"] * 100
    print(f"{'='*60}")
    print(f"  SYMBOL    : {data['symbol']}")
    print(f"  SIGNAL    : {sig}")
    print(f"  CONFIDENCE: {conf:.1f}%")
    print(f"  LTP       : ₹{data['marketData']['ltp']:,.2f}")
    print(f"  STOP LOSS : ₹{data['stopLoss']:,.2f}")
    print(f"  TARGET    : ₹{data['target']:,.2f}")
    print(f"  RISK:REWARD: 1:{data['riskReward']}")
    print(f"{'='*60}")
    print(f"\nReasoning: {data['reasoning']}\n")
    print("Agent Breakdown:")
    for agent in data["agentOutputs"]:
        print(f"  [{agent['signal']:7s}] {agent['agent']:35s} | Conf: {agent['confidence']*100:.0f}%")
    print()


def cmd_scan(universe: str, top_n: int):
    from brokers import MockBroker
    from scanner import MarketScanner
    broker = MockBroker()
    scanner = MarketScanner(broker)
    print(f"\nScanning {universe} universe ...\n")
    result = scanner.scan(universe=universe, top_n=top_n)
    opps = result["opportunities"]
    print(f"Scanned {result['scannedCount']} symbols → {len(opps)} opportunities\n")
    print(f"{'#':>3}  {'SYMBOL':<12} {'SIGNAL':<10} {'CONF':>6}  {'LTP':>10}  {'SL':>10}  {'TARGET':>10}  {'R:R':>6}")
    print("-" * 75)
    for i, opp in enumerate(opps, 1):
        print(
            f"{i:>3}  {opp['symbol']:<12} {opp['finalSignal']:<10} "
            f"{opp['confidence']*100:>5.1f}%  "
            f"₹{opp['ltp']:>9,.2f}  ₹{opp['stopLoss']:>9,.2f}  "
            f"₹{opp['target']:>9,.2f}  1:{opp['riskReward']:>4}"
        )
    print()


def cmd_server():
    import uvicorn
    cfg = CONFIG["api"]
    print(f"\nStarting FastAPI server → http://{cfg['host']}:{cfg['port']}")
    print(f"API docs at: http://localhost:{cfg['port']}/docs\n")
    uvicorn.run("api.main:app", host=cfg["host"], port=cfg["port"], reload=cfg.get("reload", True))


def cmd_ui():
    import subprocess
    print("\nStarting Streamlit dashboard ...\n")
    port = CONFIG["ui"].get("port", 8501)
    subprocess.run(["streamlit", "run", "ui/app.py", "--server.port", str(port)])


def main():
    parser = argparse.ArgumentParser(
        description="Multi-Agent AI Trading System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py analyze RELIANCE
  python main.py analyze NIFTY --timeframe 5m
  python main.py scan NIFTY50
  python main.py scan BANKNIFTY --top 10
  python main.py server
  python main.py ui
        """,
    )
    sub = parser.add_subparsers(dest="command")

    p_analyze = sub.add_parser("analyze", help="Analyze a symbol")
    p_analyze.add_argument("symbol", type=str, help="NSE symbol (e.g. RELIANCE)")
    p_analyze.add_argument("--timeframe", "-t", default="15m", help="Candle timeframe")

    p_scan = sub.add_parser("scan", help="Run market scanner")
    p_scan.add_argument("universe", nargs="?", default="NIFTY50",
                        choices=["NIFTY50", "BANKNIFTY", "ALL"])
    p_scan.add_argument("--top", "-n", type=int, default=20, dest="top_n")

    sub.add_parser("server", help="Start FastAPI server")
    sub.add_parser("ui", help="Start Streamlit dashboard")

    args = parser.parse_args()

    if args.command == "analyze":
        cmd_analyze(args.symbol.upper(), args.timeframe)
    elif args.command == "scan":
        cmd_scan(args.universe, args.top_n)
    elif args.command == "server":
        cmd_server()
    elif args.command == "ui":
        cmd_ui()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
