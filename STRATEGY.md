# Strategy

Conservative BTC preservation. The score is final BTC times
(1 - worst drawdown), every trade costs 0.3% and must be at least
20% of total holdings, so the bot trades rarely and small.

- Assets: ETH, SOL, RAY quoted in BTC (15-minute candles, stdin JSON lines).
- Entry: only in a clear sustained uptrend — EMA8 above EMA20 by 0.4%,
  close above EMA20 by 0.6%, 1-hour return above 1.2% and 3-hour return
  above 2%. Buy 20% of total holdings, at most 1 position at a time.
- Exit: sell the whole position when price falls below EMA20, drops
  1.2% from its post-entry peak, loses 1.2%, or gains 2%.
- Cooldown: 24 candles per asset after an exit, to avoid fee churn.
- Otherwise hold. If no trade has happened late in the window, one
  small ETH position is taken so the entry is prize-eligible.
