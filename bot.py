import os
import ccxt
import pandas as pd
import pandas_ta as ta
import requests

SYMBOLS = ["BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT"]
TIMEFRAME = "15m"
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

exchange = ccxt.binanceusdm({"enableRateLimit": True})


def send_telegram(msg: str):
  url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
  requests.post(
      url,
      json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "Markdown"},
      timeout=10,
  )


def check_pair(symbol: str):
  ohlcv = exchange.fetch_ohlcv(symbol, timeframe=TIMEFRAME, limit=250)
  df = pd.DataFrame(
      ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"]
  )

  df["ema_200"] = ta.ema(df["close"], length=200)
  df["rsi"] = ta.rsi(df["close"], length=14)
  df["atr"] = ta.atr(df["high"], df["low"], df["close"], length=14)
  df["adx"] = ta.adx(df["high"], df["low"], df["close"], length=14)["ADX_14"]

  prev = df.iloc[-3]
  curr = df.iloc[-2]

  price = curr["close"]
  ema = curr["ema_200"]
  rsi = curr["rsi"]
  prev_rsi = prev["rsi"]
  atr = curr["atr"]
  adx = curr["adx"]

  if adx < 20:
    print(f"{symbol}: NEUTRAL (Choppy market, ADX {adx:.1f})")
    return

  if price > ema and prev_rsi <= 45 and rsi > 45:
    entry = round(price - (0.5 * atr), 2)
    sl = round(entry - (1.5 * atr), 2)
    tp = round(entry + (3.0 * atr), 2)
    send_telegram(
        f"🟢 *LONG {symbol}* (`{TIMEFRAME}`)\n"
        f"Current: `${price}`\n\n"
        f"🎯 *Limit Entry:* `${entry}`\n"
        f"🛑 *Stop Loss:* `${sl}`\n"
        f"💰 *Take Profit:* `${tp}`\n"
        f"📊 ADX: `{adx:.1f}` | RSI: `{rsi:.1f}`"
    )
  elif price < ema and prev_rsi >= 55 and rsi < 55:
    entry = round(price + (0.5 * atr), 2)
    sl = round(entry + (1.5 * atr), 2)
    tp = round(entry - (3.0 * atr), 2)
    send_telegram(
        f"🔴 *SHORT {symbol}* (`{TIMEFRAME}`)\n"
        f"Current: `${price}`\n\n"
        f"🎯 *Limit Entry:* `${entry}`\n"
        f"🛑 *Stop Loss:* `${sl}`\n"
        f"💰 *Take Profit:* `${tp}`\n"
        f"📊 ADX: `{adx:.1f}` | RSI: `{rsi:.1f}`"
    )
  else:
    print(f"{symbol}: NEUTRAL (Waiting for setup)")


if __name__ == "__main__":
  for pair in SYMBOLS:
    try:
      check_pair(pair)
    except Exception as e:
      print(f"Error on {pair}: {e}")
