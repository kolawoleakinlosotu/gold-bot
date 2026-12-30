import os, time, requests
import yfinance as yf
import pandas as pd
from flask import Flask
import threading

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

def send_msg(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": text})

def get_rsi(data, period=14):
    delta = data.diff()
    gain = (delta.where(delta > 0, 0)).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def check_gold():
    df1h = yf.download("GC=F", period="5d", interval="1h", progress=False)
    df1h['EMA50'] = df1h['Close'].ewm(span=50).mean()
    price_1h = float(df1h['Close'].iloc[-1])
    ema_1h = float(df1h['EMA50'].iloc[-1])
    uptrend = price_1h > ema_1h

    df15 = yf.download("GC=F", period="2d", interval="15m", progress=False)
    df15['EMA50'] = df15['Close'].ewm(span=50).mean()
    df15['RSI'] = get_rsi(df15['Close'])
    price = float(df15['Close'].iloc[-1])
    ema15 = float(df15['EMA50'].iloc[-1])
    rsi = float(df15['RSI'].iloc[-1])

    if uptrend and abs(price - ema15) < 3 and 30 <= rsi <= 42:
        msg = f"🟢 GOLD BUY - Pepperstone\nEntry: {price:.2f}\nSL: {price-5:.2f} (Risk $5 at 0.01 lot)\nTP1: {price+5:.2f} (+$5)\nTP2: {price+10:.2f} (+$10)\nR:R 1:2 | RSI: {rsi:.1f} | 1H Uptrend"
        send_msg(msg)

    if not uptrend and abs(price - ema15) < 3 and 58 <= rsi <= 70:
        msg = f"🔴 GOLD SELL - Pepperstone\nEntry: {price:.2f}\nSL: {price+5:.2f} (Risk $5 at 0.01 lot)\nTP1: {price-5:.2f} (+$5)\nTP2: {price-10:.2f} (+$10)\nR:R 1:2 | RSI: {rsi:.1f} | 1H Downtrend"
        send_msg(msg)

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot is running"

def loop():
    send_msg("✅ Gold Neo Bot is LIVE - Pepperstone | $5 Risk | 1:2 R:R")
    while True:
        try:
            check_gold()
        except Exception as e:
            print(e)
        time.sleep(900)

threading.Thread(target=loop).start()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
