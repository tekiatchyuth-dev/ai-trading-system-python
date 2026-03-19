"""
Basic smoke tests for all agents.
Run: pytest tests/
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from brokers.mock_broker import MockBroker
from agents import RSIAgent, MovingAverageAgent, SmartMoneyAgent, VolumeAgent, NewsSentimentAgent
from agents.base_agent import Signal
from core_engine import CoreAnalysisEngine

broker = MockBroker()
market_data = broker.get_data("RELIANCE")


def test_rsi_agent():
    agent = RSIAgent()
    result = agent.analyze(market_data)
    assert result.agent == "RSI Agent"
    assert result.signal in Signal
    assert 0 <= result.confidence <= 1


def test_ma_agent():
    agent = MovingAverageAgent()
    result = agent.analyze(market_data)
    assert result.agent == "Moving Average Agent"
    assert result.signal in Signal
    assert 0 <= result.confidence <= 1


def test_smc_agent():
    agent = SmartMoneyAgent()
    result = agent.analyze(market_data)
    assert result.agent == "Smart Money Concept Agent"
    assert result.signal in Signal


def test_volume_agent():
    agent = VolumeAgent()
    result = agent.analyze(market_data)
    assert result.agent == "Volume Agent"
    assert result.signal in Signal


def test_news_sentiment_agent():
    agent = NewsSentimentAgent()
    result = agent.analyze(market_data)
    assert result.agent == "News Sentiment Agent"
    assert result.signal in Signal


def test_core_engine():
    engine = CoreAnalysisEngine(broker)
    report = engine.analyze("TCS")
    assert report.final_signal in ("CALL", "PUT", "NO_TRADE")
    assert 0 <= report.confidence <= 1
    assert len(report.agent_outputs) > 0
    print(f"\nTCS: {report.final_signal} ({report.confidence*100:.1f}%) | SL={report.stop_loss} | Target={report.target}")


def test_all_symbols():
    symbols = ["RELIANCE", "TCS", "HDFCBANK", "NIFTY", "BANKNIFTY"]
    engine = CoreAnalysisEngine(broker)
    for sym in symbols:
        report = engine.analyze(sym)
        assert report.final_signal in ("CALL", "PUT", "NO_TRADE")
        print(f"{sym}: {report.final_signal} ({report.confidence*100:.1f}%)")
