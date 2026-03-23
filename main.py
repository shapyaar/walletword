import mnemonic
import time
import requests
import threading
import os
import random  # اضافه شد برای حل مشکل AttributeError
from flask import Flask, render_template_string
from eth_account import Account

# --- تنظیمات شما ---
TARGET_ADDRESS = os.getenv("TARGET_ADDRESS", "آدرس_ولت_خودت").lower().strip()
TELEGRAM_TOKEN = os.getenv("8616264397:AAGzauvZsP_3VHMrjllvJb-9PrfhPB6eA4c")
CHAT_ID = os.getenv("@wallexpo")

app = Flask(__name__)

stats = {
    "total_attempts": 0,
    "valid_mnemonics": 0,
    "last_phrase": "Starting...",
    "last_address": "None",
    "start_time": time.time()
}

Account.enable_unaudited_hdwallet_features()

def send_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=5)
    except: pass

def recovery_worker():
    mnemo = mnemonic.Mnemonic("english")
    words_list = mnemo.wordlist
    
    while True:
        stats["total_attempts"] += 1
        # اصلاح شده: استفاده از random.sample به جای mnemonic.random.sample
        phrase = " ".join(random.sample(words_list, 12))
        
        if mnemo.check(phrase):
            stats["valid_mnemonics"] += 1
            try:
                acct = Account.from_mnemonic(phrase)
                addr = acct.address.lower()
                
                stats["last_phrase"] = phrase
                stats["last_address"] = addr
                
                if addr == TARGET_ADDRESS:
                    found_msg = f"🎯 پیدا شد!\nWords: {phrase}\nAddr: {addr}"
                    send_telegram(found_msg)
                    break
                
                if stats["valid_mnemonics"] % 100000 == 0:
                    send_telegram(f"✅ وضعیت: {stats['total_attempts']} تست انجام شد.")
            except: continue

@app.route('/')
def index():
    uptime = round((time.time() - stats["start_time"]) / 3600, 2)
    return f"Attempts: {stats['total_attempts']} | Valid: {stats['valid_mnemonics']} | Uptime: {uptime}h"

if __name__ == "__main__":
    threading.Thread(target=recovery_worker, daemon=True).start()
    # تغییر پورت به 8000 برای هماهنگی با Health Check کویب
    app.run(host='0.0.0.0', port=8000)
