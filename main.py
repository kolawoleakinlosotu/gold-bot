import os, requests
import pandas as pd

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

def send_msg(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": CHAT_ID, "text": text}, timeout=30)
    print("Telegram:", r.status_code, r.text)

def get_rsi(data, period=14):
    delta = data.diff()
    gain = (delta.where(delta > 0, 0)).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def extract_candles(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("candles", "data", "bars", "items", "ohlc", "result"):
            if isinstance(data.get(key), list):
                return data[key]
        for value in data.values():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                return value
    return []

def get_close(interval):
    url = "https://biquote.io/api/XAUUSD/ohlc"
    r = requests.get(url, params={"interval": interval, "limit": 200}, timeout=30)
    print(f"biquote {interval}:", r.status_code)
    r.raise_for_status()
    candles = extract_candles(r.json())
    print(f"{interval} candles received:", len(candles))
    if candles:
        print("First candle sample:", candles[0])
        print("Last candle sample:", candles[-1])
    # Sort oldest to newest if time field exists
    candles = sorted(candles, key=lambda c: str(c.get("openTime") or c.get("time") or c.get("timestamp") or ""))
    closes = [float(c["close"]) for c in candles if c.get("close") is not None]
    series = pd.Series(closes, dtype="float64").dropna()
    if len(series) < 60:
        raise RuntimeError(f"Not enough {interval} data: {len(series)} candles")
    return series

def check_gold():
    close1h = get_close("1h")
    price_1h = float(close1h.iloc[-1])
    ema_1h = float(close1h.ewm(span=50).mean().iloc[-1])
    uptrend = price_1h > ema_1h

    close15 = get_close("15m")
    price = float(close15.iloc[-1])
    ema15 = float(close15.ewm(span=50).mean().iloc[-1])
    rsi = float(get_rsi(close15).iloc[-1])

    print(f"Price: {price:.2f} | EMA15: {ema15:.2f} | RSI: {rsi:.1f} | 1H Uptrend: {uptrend}")

    if uptrend and abs(price - ema15) < 3 and 30 <= rsi <= 42:
        msg = f"🟢 GOLD BUY - Pepperstone\nEntry: {price:.2f}\nSL: {price-5:.2f} (Risk $5 at 0.01 lot)\nTP1: {price+5:.2f} (+$5)\nTP2: {price+10:.2f} (+$10)\nR:R 1:2 | RSI: {rsi:.1f} | 1H Uptrend"
        send_msg(msg)

    if not uptrend and abs(price - ema15) < 3 and 58 <= rsi <= 70:
        msg = f"🔴 GOLD SELL - Pepperstone\nEntry: {price:.2f}\nSL: {price+5:.2f} (Risk $5 at 0.01 lot)\nTP1: {price-5:.2f} (+$5)\nTP2: {price-10:.2f} (+$10)\nR:R 1:2 | RSI: {rsi:.1f} | 1H Downtrend"
        send_msg(msg)

if __name__ == "__main__":
    if os.getenv("SEND_STARTUP") == "true":
        send_msg("✅ Gold Neo Bot is LIVE - Pepperstone | $5 Risk | 1:2 R:R")
    check_gold()
    print("Check complete")
