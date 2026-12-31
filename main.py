import os, requests
import yfinance as yf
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

def close_series(df):
    close = df['Close']
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    return close.dropna()

def check_gold():
    df1h = yf.download("GC=F", period="5d", interval="1h", progress=False, auto_adjust=False)
    close1h = close_series(df1h)
    ema1h = close1h.ewm(span=50).mean()
    price_1h = float(close1h.iloc[-1])
    ema_1h = float(ema1h.iloc[-1])
    uptrend = price_1h > ema_1h

    df15 = yf.download("GC=F", period="2d", interval="15m", progress=False, auto_adjust=False)
    close15 = close_series(df15)
    ema15_series = close15.ewm(span=50).mean()
    rsi_series = get_rsi(close15)
    price = float(close15.iloc[-1])
    ema15 = float(ema15_series.iloc[-1])
    rsi = float(rsi_series.iloc[-1])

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
