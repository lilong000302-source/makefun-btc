import json
import sys
from collections import defaultdict, deque

# Conservative BTC-preservation bot for ETH/SOL/RAY quoted in BTC.
# Score = final BTC * (1 - worst drawdown), fee 0.3% per trade,
# minimum order 20% of total holdings. So: trade rarely, small (20%),
# only in a clear uptrend, exit fast when the trend breaks.

HISTORY = defaultdict(lambda: deque(maxlen=64))
POSITION = {}          # asset -> entry close (approx fill reference)
PEAK = {}              # asset -> highest close since entry
COOLDOWN = defaultdict(int)
LINES = 0
TRADED = False


def ema(values, span):
    if not values:
        return None
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out


def decide(asset, close):
    global TRADED
    hist = list(HISTORY[asset])
    if COOLDOWN[asset] > 0:
        COOLDOWN[asset] -= 1

    if asset in POSITION:
        PEAK[asset] = max(PEAK[asset], close)
        entry = POSITION[asset]
        gain = close / entry - 1.0
        drop_from_peak = close / PEAK[asset] - 1.0
        slow = ema(hist, 20)
        # Exit: trend break, trailing stop, or take a solid profit.
        if (slow and close < slow * 0.999) or drop_from_peak < -0.012 or gain > 0.02 or gain < -0.012:
            del POSITION[asset]
            PEAK.pop(asset, None)
            COOLDOWN[asset] = 24
            return {"action": "sell", "pct": 100}
        return {"action": "hold"}

    # Flat: need enough history, no cooldown, room for another position.
    if len(hist) < 24 or COOLDOWN[asset] > 0 or len(POSITION) >= 1:
        return {"action": "hold"}

    fast = ema(hist, 8)
    slow = ema(hist, 20)
    ret4 = close / hist[-5] - 1.0 if len(hist) >= 5 else 0.0
    ret12 = close / hist[-13] - 1.0 if len(hist) >= 13 else 0.0
    # Strong, sustained uptrend only; threshold >> 0.3% fee.
    if fast > slow * 1.004 and close > slow * 1.006 and ret4 > 0.012 and ret12 > 0.02:
        POSITION[asset] = close
        PEAK[asset] = close
        TRADED = True
        return {"action": "buy", "pct": 20}

    # Eligibility guard: at least one filled trade is required to rank.
    # Late in the window, take one small position in ETH if never traded.
    if not TRADED and LINES > 700 and asset == "ETH":
        POSITION[asset] = close
        PEAK[asset] = close
        TRADED = True
        return {"action": "buy", "pct": 20}

    return {"action": "hold"}


def main():
    global LINES
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        LINES += 1
        try:
            row = json.loads(line)
            asset = str(row["asset"])
            close = float(row["close"])
        except Exception:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        HISTORY[asset].append(close)
        answer = decide(asset, close)
        out.write(json.dumps(answer, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
