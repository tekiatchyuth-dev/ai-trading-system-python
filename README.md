# Multi-Agent AI Trading Decision System

A production-grade, config-driven AI trading signal engine for **Indian stock markets (NSE / NIFTY)**.

Five specialized AI agents analyze market data independently and their weighted signals are aggregated into a final **CALL / PUT / NO_TRADE** decision with stop-loss, target, and risk-reward ratio.

---

## Architecture

```
                         ┌─────────────────────────────┐
                         │       NSE / Broker API       │
                         │  (Zerodha / Angel / Mock)    │
                         └────────────┬────────────────┘
                                      │  OHLCV + LTP
                         ┌────────────▼────────────────┐
                         │    Core Analysis Engine      │
                         └──┬──────┬───┬───────┬───────┘
                            │      │   │       │
              ┌─────────────▼─┐ ┌──▼─┐ │ ┌────▼───────┐
              │   RSI Agent   │ │ MA │ │ │ Volume     │
              │   (20%)       │ │(20%)│ │ │ Agent (15%)│
              └───────────────┘ └────┘ │ └────────────┘
                                       │
              ┌────────────────┐ ┌─────▼──────────────┐
              │  SMC Agent     │ │ News Sentiment      │
              │  (25%)         │ │ Agent (20%) + LLM   │
              └────────────────┘ └────────────────────┘
                                       │
                         ┌─────────────▼─────────────┐
                         │   Weighted Score Engine    │
                         │   + Risk Manager (ATR)     │
                         └─────────────┬─────────────┘
                                       │
                         ┌─────────────▼────────────┐
                         │  CALL / PUT / NO_TRADE    │
                         │  SL · Target · R:R Ratio  │
                         └──────────────────────────┘
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Analyze a symbol (CLI)

```bash
python main.py analyze RELIANCE
python main.py analyze NIFTY --timeframe 5m
python main.py analyze HDFCBANK --timeframe 1h
```

### 3. Scan the market

```bash
python main.py scan NIFTY50
python main.py scan BANKNIFTY --top 10
```

### 4. Start the FastAPI server

```bash
python main.py server
# API docs → http://localhost:8000/docs
```

### 5. Start the Streamlit dashboard

```bash
python main.py ui
# Dashboard → http://localhost:8501
```

---

## Project Structure

```
trading_system/
├── config/
│   ├── __init__.py          # Config loader
│   └── config.yaml          # All system settings
│
├── agents/                  # 5 AI trading agents
│   ├── base_agent.py        # AgentResult, Signal, BaseAgent interface
│   ├── rsi_agent.py         # RSI analysis (14-period)
│   ├── moving_average_agent.py  # SMA/EMA golden/death cross
│   ├── smart_money_agent.py # SMC: Order Blocks, FVGs, market structure
│   ├── volume_agent.py      # Volume spike + buy/sell pressure
│   └── news_sentiment_agent.py  # LLM-powered news sentiment
│
├── core_engine/
│   └── engine.py            # CoreAnalysisEngine — runs all agents
│
├── scanner/
│   └── market_scanner.py    # Market scanner — concurrent symbol analysis
│
├── risk/
│   └── risk_manager.py      # ATR-based SL/Target/RR calculation
│
├── brokers/                 # Pluggable broker adapters
│   ├── base.py              # BrokerInterface, MarketSnapshot, Candle
│   ├── mock_broker.py       # Mock data (no credentials needed)
│   └── zerodha_broker.py    # Zerodha Kite Connect adapter
│
├── llm/                     # Pluggable LLM providers
│   ├── base.py              # LLMProvider interface + sentiment parser
│   ├── mock_llm.py          # Mock (no API key needed)
│   ├── openai_llm.py        # OpenAI GPT-4o-mini
│   └── ollama_llm.py        # Local Ollama LLaMA3
│
├── api/
│   ├── main.py              # FastAPI app
│   └── routes.py            # /api/analyze, /api/scan, /api/symbols
│
├── ui/
│   └── app.py               # Streamlit dashboard
│
├── utils/
│   ├── indicators.py        # RSI, SMA, EMA, ATR, VWAP (no TA-Lib needed)
│   └── logger.py            # Formatted console logger
│
├── main.py                  # CLI entry point
├── requirements.txt
└── README.md
```

---

## Agents

| Agent | Weight | Strategy |
|-------|--------|----------|
| RSI Agent | 20% | Oversold/Overbought detection (14-period RSI) |
| Moving Average Agent | 20% | SMA20/50 + EMA9 golden/death cross |
| Smart Money Concept Agent | 25% | Order Blocks, Fair Value Gaps, HH/HL/LL/LH |
| Volume Agent | 15% | Volume spikes, buy/sell pressure |
| News Sentiment Agent | 20% | LLM-based news headline sentiment |

---

## Configuration

All settings live in `config/config.yaml`. No code changes needed to switch providers.

### Switch Broker

```yaml
broker:
  active: "zerodha"   # mock | zerodha | angelone
  zerodha:
    api_key: "your_key"
    access_token: "your_token"
```

### Switch LLM

```yaml
llm:
  active: "openai"    # mock | openai | ollama
  openai:
    api_key: "sk-..."
    model: "gpt-4o-mini"
```

### Tune Agent Weights

```yaml
agents:
  rsi:
    weight: 0.20
    oversold_threshold: 30
    overbought_threshold: 70
  smart_money:
    weight: 0.25
  # ...
```

### Risk Parameters

```yaml
risk:
  min_confidence: 0.45      # Minimum confidence to generate a trade signal
  atr_sl_multiplier: 1.5    # Stop loss = LTP ± ATR × 1.5
  atr_target_multiplier: 2.5  # Target = LTP ± ATR × 2.5
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/symbols` | List all tradable symbols |
| POST | `/api/analyze` | Analyze a single symbol |
| GET | `/api/scan?universe=NIFTY50` | Scan market universe |
| GET | `/api/healthz` | Health check |

### Analyze Request

```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"symbol": "RELIANCE", "timeframe": "15m"}'
```

### Analyze Response

```json
{
  "symbol": "RELIANCE",
  "finalSignal": "CALL",
  "confidence": 0.71,
  "stopLoss": 2845.50,
  "target": 2948.75,
  "riskReward": 2.5,
  "agentOutputs": [
    {"agent": "RSI Agent", "signal": "BUY", "confidence": 0.82, "reasoning": "..."},
    {"agent": "Smart Money Concept Agent", "signal": "BUY", "confidence": 0.75, "reasoning": "..."}
  ],
  "reasoning": "CALL signal with 71.0% confidence. Bullish consensus: RSI Agent, SMC Agent..."
}
```

---

## Adding a New Agent

1. Create `agents/my_agent.py` inheriting `BaseAgent`
2. Implement the `analyze(market_data) -> AgentResult` method
3. Add to `agents/__init__.py`
4. Register in `core_engine/engine.py` → `_build_active_agents()`
5. Add config key under `agents:` in `config.yaml`

```python
class MyAgent(BaseAgent):
    name = "My Custom Agent"
    
    def analyze(self, market_data: MarketSnapshot) -> AgentResult:
        # your logic here
        return AgentResult(agent=self.name, signal=Signal.BUY,
                           confidence=0.75, score=0.75, reasoning="...")
```

---

## Paper Trading vs Live Trading

The system defaults to **paper trading mode** (`system.paper_trading: true` in config.yaml).

In paper mode:
- All orders are logged to console but NOT sent to the broker
- No real money is used
- Perfect for backtesting and strategy development

To enable live trading:
```yaml
system:
  paper_trading: false
```

> ⚠️ Always test thoroughly in paper mode before going live.

---

## Requirements

- Python 3.11+
- No TA-Lib required (all indicators implemented in pure Python)
- Works offline with mock broker and mock LLM

---

## License

MIT License — use freely, modify as needed.
