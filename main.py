import mnemonic
import time
import requests
import threading
import os
from flask import Flask, render_template
from eth_account import Account

# --- تنظیمات شما ---
# این مقادیر را می‌توانید اینجا بنویسید یا در پنل Koyeb به عنوان Environment Variables ست کنید
TARGET_ADDRESS = os.getenv("TARGET_ADDRESS", "آدرس_ولت_خودت_را_اینجا_بگذار").lower().strip()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "توکن_بات_تلگرام")
CHAT_ID = os.getenv("CHAT_ID", "آیدی_عددی_تلگرام")

app = Flask(__name__)

# حافظه موقت برای آمار (با ریست شدن سرور صفر می‌شود)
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
        # تولید ترکیب تصادفی
        phrase = " ".join(mnemonic.random.sample(words_list, 12))
        
        if mnemo.check(phrase):
            stats["valid_mnemonics"] += 1
            try:
                acct = Account.from_mnemonic(phrase)
                addr = acct.address.lower()
                
                stats["last_phrase"] = phrase
                stats["last_address"] = addr
                
                # اگر پیدا شد
                if addr == TARGET_ADDRESS:
                    found_msg = f"🎯 پیدا شد!\nWords: {phrase}\nAddr: {addr}"
                    send_telegram(found_msg)
                    # ذخیره در یک فایل برای احتیاط
                    with open("found.txt", "a") as f: f.write(found_msg + "\n")
                    break
                
                # گزارش وضعیت هر ۱۰۰ هزار تست معتبر به تلگرام
                if stats["valid_mnemonics"] % 100000 == 0:
                    send_telegram(f"✅ سرور زنده است.\nتست‌های انجام شده: {stats['total_attempts']}")
            except: continue

@app.route('/')
def index():
    uptime = round((time.time() - stats["start_time"]) / 3600, 2)
    return render_template('index.html', stats=stats, target=TARGET_ADDRESS, uptime=uptime)

if __name__ == "__main__":
    # شروع جستجو در پس‌زمینه
    threading.Thread(target=recovery_worker, daemon=True).start()
    # شروع سرور وب روی پورت ۸۰۸۰ (پیش‌فرض کویب)
    app.run(host='0.0.0.0', port=8080)
