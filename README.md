# Polymarket Crypto Arbitrage Bot

Detects and logs arbitrage opportunities between Polymarket's **5-minute** and **15-minute** crypto up/down prediction markets.

## How It Works

Polymarket runs overlapping short-term prediction markets where you bet whether a crypto asset will end higher or lower than its opening price. At every 15-minute boundary, a 5m and a 15m market share the same expiration. At that moment, buying one side of each market guarantees a $1 payout — so if the combined ask prices are below $1.00 (after fees), there's an arbitrage profit.

Below are two real instances where the BTC 5m and 15m markets had overlapping ask prices below $1.00, creating an arbitrage opportunity:

**Example 1 — 37¢ down + 47¢ up, 19% profit before fees**
![BTC arb example 1](img/Screenshot%202026-02-16%20182834.png)

**Example 2 — 85¢ down + 4¢ up, 12% profit before fees**
![BTC arb example 2](img/Screenshot%202026-02-24%20214454.png)

### Strategy

1. **Market alignment** — wait until the next 5m and 15m window share the same end time (happens every 15 minutes).
2. **Butterfly selection** — compare opening prices across both timeframes. Pick the "under" side of the 5m market and the "over" side of the 15m market (or vice versa), so both tokens pay out on the same price direction.
3. **Live orderbook** — subscribe to both tokens via Polymarket's WebSocket CLOB feed.
4. **Arb check** — every 100ms, check if `best_ask_5m + best_ask_15m < 1.00` after fee adjustment.
5. **Log** — profitable opportunities are written to disk in msgpack format for analysis.
6. **Trade** — a trading module was in work, but the arb window slowly closed and I moved on.




### Fee Model

Polymarket charges a fee modeled as:

```
fee = C × feeRate × p × (1 - p)
```

The taker fee rate of 0.07 for crypto markets is used

Polymarket fee info here: https://docs.polymarket.com/trading/fees

## Project Structure

```
main.py              # Entry point — orchestrates sessions per ticker
readmsgpack.py       # Reads through logs and totals all past trades
src/
  calculator.py      # Fee adjustment, arb detection, position sizing
  market.py          # Polymarket API wrapper (market data + price-to-beat)
  websocket.py       # WebSocket CLOB subscription handler
  utils.py           # Market alignment timing + butterfly token selection
  logger.py          # Async msgpack logger
serverlogs/          # log snapshots
```

## Usage

```bash
pip install -r requirements.txt

# Run for a specific ticker (default: sol)
python main.py btc
python main.py eth
python main.py sol
python main.py xrp

# Enable debug output (prints orderbook levels and profit calculations)
python main.py btc --debug
```

Supported tickers: `btc`, `eth`, `sol`, `xrp`, `doge`, `bnb`, `hype`

## Requirements

- Python 3.11+
- `msgpack`, `requests`, `pytz`, `websockets`

## Log Format

Trades are logged as msgpack records with these fields:

| Field | Description |
|---|---|
| `ticker` | Asset symbol (e.g. `BTC`) |
| `profit` | Expected net profit in USD |
| `cost` | Total investment required |
| `total_buy` | Number of shares to buy on each side |
| `five_best_ask` | Best ask on the 5m market |
| `fifteen_best_ask` | Best ask on the 15m market |
| `five_top7_asks` | Top 7 ask levels on the 5m market |
| `fifteen_top7_asks` | Top 7 ask levels on the 15m market |
| `ts` | Unix timestamp |

## Reading Logs
Logs are written to `logs/trades_{ticker}.msgpack` and `logs/general_{ticker}.msgpack`.

`readmsgpack.py` is a full script to summarize all previously logged trades. It attempts to skip duplicate logged trades by checking if the price has changed between snapshots.

### Example code to read individual logs
```python
import msgpack, json

file = "serverlogs/trades_btc.msgpack"

with open(file, "rb") as f:
    unpacker = msgpack.Unpacker(f, raw=False)
    for record in unpacker:
        print(json.dumps(record, indent=2))
```
