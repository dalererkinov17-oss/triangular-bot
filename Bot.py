#!/usr/bin/env python3
import requests
import itertools
from telegram import Update
from telegram.ext import Updater, CommandHandler, CallbackContext

TELEGRAM_TOKEN = "8291174213:AAFs7i87cBnowg6RIvcPLSssflfNHDUdcN4"
START_ASSET = "USDT"
FEE_RATE = 0.01
MIN_PROFIT_PERCENT = 1.1
TOP_N = 10

def get_trading_pairs():
    url = "https://api.binance.com/api/v3/exchangeInfo"
    data = requests.get(url).json()
    return {s['symbol'] for s in data['symbols'] if s['status'] == 'TRADING'}

TRADING_PAIRS = get_trading_pairs()

def get_price(symbol):
    try:
        resp = requests.get(f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={symbol}", timeout=5)
        if resp.status_code == 200:
            return float(resp.json()["bidPrice"]), float(resp.json()["askPrice"])
    except:
        return None, None
    return None, None

def trade(amount, pair, reverse=False):
    if pair not in TRADING_PAIRS:
        return None
    bid, ask = get_price(pair)
    if bid is None or ask is None:
        return None
    if reverse:
        return (amount / ask) * (1 - FEE_RATE)
    else:
        return amount * bid * (1 - FEE_RATE)

def evaluate_triangle(coin1, coin2):
    start = 100.0
    amount1 = trade(start, f"{coin1}USDT", reverse=True)
    if amount1 is None:
        return None
    pair1 = f"{coin1}{coin2}"
    pair2 = f"{coin2}{coin1}"
    amount2 = trade(amount1, pair1) or trade(amount1, pair2, reverse=True)
    if amount2 is None:
        return None
    amount3 = trade(amount2, f"{coin2}USDT")
    if amount3 is None:
        return None
    profit_pct = ((amount3 - start) / start) * 100
    return {"path": f"USDT -> {coin1} -> {coin2} -> USDT", "profit_pct": profit_pct}

def signal(update: Update, context: CallbackContext):
    symbols = [s.replace("USDT","") for s in TRADING_PAIRS if s.endswith("USDT") and s != "USDTUSDT"]
    results = []
    for c1, c2 in itertools.permutations(symbols, 2):
        res = evaluate_triangle(c1, c2)
        if res and res["profit_pct"] >= MIN_PROFIT_PERCENT:
            results.append(res)
    results.sort(key=lambda x: x["profit_pct"], reverse=True)
    top_results = results[:TOP_N]
    if not top_results:
        update.message.reply_text("Hozir 1.1% foyda beradigan arbitrage yo‘q.")
        return
    for r in top_results:
        msg = f"🔺 Triangular Arbitrage Signal 🔺\\n{r['path']}\\nProfit: {r['profit_pct']:.2f}%\\nFee: {FEE_RATE*100:.4f}%"
        update.message.reply_text(msg)

def main():
    updater = Updater(TELEGRAM_TOKEN)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("signal", signal))
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
