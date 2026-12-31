import os, requests
import pandas as pd
from datetime import datetime, timezone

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
    candles = sorted(candles, key=lambda c: str(c.get("openTime") or c.get("time") or c.get("timestamp") or ""))
    closes = [float(c["close"]) for c in candles if c.get("close") is not None]
    series = pd.Series(closes, dtype="float64").dropna()
    print(f"{interval} candles received:", len(series))
    if len(series) < 60:
        raise RuntimeError(f"Not enough {interval} data: {len(series)} candles")
    return series

def check_gold():
    now_utc = datetime.now(timezone.utc)
    hour_utc = now_utc.hour
    weekday = now_utc.weekday()
    in_session = weekday < 5 and 8 <= hour_utc < 21
    print(f"UTC hour: {hour_utc} | Weekday: {weekday} | In session 9am-10pm Lagos: {in_session}")

    close1h = get_close("1h")
    price_1h = float(close1h.iloc[-1])
    ema_1h = float(close1h.ewm(span=50).mean().iloc[-1])
    uptrend = price_1h > ema_1h

    close15 = get_close("15m")
    price = float(close15.iloc[-1])
    ema15 = float(close15.ewm(span=50).mean().iloc[-1])
    rsi15 = float(get_rsi(close15).iloc[-1])
    distance_ema15 = abs(price - ema15)

    close5 = get_close("5m")
    ema20_5 = close5.ewm(span=20).mean()
    prev_close5 = float(close5.iloc[-3])
    prev_ema5 = float(ema20_5.iloc[-3])
    last_close5 = float(close5.iloc[-2])
    last_ema5 = float(ema20_5.iloc[-2])
    rsi5 = float(get_rsi(close5).iloc[-2])
    buy_confirm = prev_close5 <= prev_ema5 and last_close5 > last_ema5
    sell_confirm = prev_close5 >= prev_ema5 and last_close5 < last_ema5

    print(f"Price: {price:.2f} | EMA15: {ema15:.2f} | RSI15: {rsi15:.1f} | 1H Uptrend: {uptrend}")
    print(f"5m close: {last_close5:.2f} | EMA20_5m: {last_ema5:.2f} | RSI5: {rsi5:.1f} | BuyConfirm: {buy_confirm} | SellConfirm: {sell_confirm}")

    if os.getenv("HEARTBEAT") == "true":
        trend = "Uptrend" if uptrend else "Downtrend"
        send_msg(f"Gold Neo Bot Alive\nPrice: {price:.2f}\n1H Trend: {trend}\nEMA15: {ema15:.2f} | RSI15: {rsi15:.1f}\nSignals active 9am-10pm Lagos, Mon-Fri")

    if in_session and uptrend and distance_ema15 < 3 and 30 <= rsi15 <= 42 and buy_confirm:
        entry = last_close5
        msg = (
            f"🟢 GOLD BUY - Pepperstone\n"
            f"Entry: {entry:.2f}\n"
            f"SL: {entry-5:.2f} (Risk $5 at 0.01 lot)\n"
            f"TP1: {entry+5:.2f} (+$5)\n"
            f"TP2: {entry+10:.2f} (+$10)\n"
            f"R:R 1:2\n\n"
            f"WHY THIS SIGNAL:\n"
            f"• 1H Trend: Uptrend - Price {price_1h:.2f} is above EMA50 {ema_1h:.2f} (+{price_1h-ema_1h:.2f})\n"
            f"• 15m Pullback: Price {price:.2f} pulled back to EMA50 {ema15:.2f} (only ${distance_ema15:.2f} away)\n"
            f"• RSI15: {rsi15:.1f} - In buy zone 30-42, pullback not overextended\n"
            f"• 5m Confirm: Closed back above EMA20 - was {prev_close5:.2f} below {prev_ema5:.2f}, now {last_close5:.2f} above {last_ema5:.2f}\n"
            f"• RSI5: {rsi5:.1f}\n"
            f"• Session: Active, 9am-10pm Lagos\n\n"
            f"Check chart before entering. Skip if price moved >$2 from entry."
        )
        send_msg(msg)

    if in_session and not uptrend and distance_ema15 < 3 and 58 <= rsi15 <= 70 and sell_confirm:
        entry = last_close5
        msg = (
            f"🔴 GOLD SELL - Pepperstone\n"
            f"Entry: {entry:.2f}\n"
            f"SL: {entry+5:.2f} (Risk $5 at 0.01 lot)\n"
            f"TP1: {entry-5:.2f} (+$5)\n"
            f"TP2: {entry-10:.2f} (+$10)\n"
            f"R:R 1:2\n\n"
            f"WHY THIS SIGNAL:\n"
            f"• 1H Trend: Downtrend - Price {price_1h:.2f} is below EMA50 {ema_1h:.2f} ({price_1h-ema_1h:.2f})\n"
            f"• 15m Pullback: Price {price:.2f} pulled back up to EMA50 {ema15:.2f} (only ${distance_ema15:.2f} away)\n"
            f"• RSI15: {rsi15:.1f} - In sell zone 58-70, pullback not overextended\n"
            f"• 5m Confirm: Closed back below EMA20 - was {prev_close5:.2f} above {prev_ema5:.2f}, now {last_close5:.2f} below {last_ema5:.2f}\n"
            f"• RSI5: {rsi5:.1f}\n"
            f"• Session: Active, 9am-10pm Lagos\n\n"
            f"Check chart before entering. Skip if price moved >$2 from entry."
        )
        send_msg(msg)

if __name__ == "__main__":
    if os.getenv("SEND_STARTUP") == "true":
        send_msg("Gold Neo Bot HYBRID LIVE\n1H Trend + 15m Pullback + 5m Confirm | $5 Risk | 1:2 R:R\nSignals 9am-10pm Lagos, Mon-Fri")
    check_gold()
    print("Check complete")
