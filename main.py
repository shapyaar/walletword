import mnemonic
import time
import requests
import threading
import os
import random
import io
from flask import Flask
from eth_account import Account

# --- تنظیمات شما ---
TARGET_ADDRESSES = ["0x170d783F49f517F64b4672b6530064b195176099", "0x967e9989a581a34875bE1BD49944feD277Ada7F4"] # آدرس‌های خودت را اینجا بگذار
TELEGRAM_TOKEN = "8616264397:AAGzauvZsP_3VHMrjllvJb-9PrfhPB6eA4c"
CHAT_ID = -1003533610913

app = Flask(__name__)
Account.enable_unaudited_hdwallet_features()

# حافظه برای گزارش‌دهی
found_buffer = [] # لیست کلمات معتبر برای گزارش ۵ دقیقه‌ای
stats = {"total": 0, "valid": 0, "start_time": time.time()}

def send_telegram_file(content):
    """ارسال لیست کلمات به صورت فایل برای جلوگیری از شلوغی چت"""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendDocument"
        files = {'document': ('report.txt', content)}
        requests.post(url, data={'chat_id': CHAT_ID, 'caption': f"📊 گزارش ۵ دقیقه اخیر\nتعداد تست: {stats['total']}"}, files=files, timeout=10)
    except: pass

def reporter_thread():
    """وظیفه این بخش ارسال گزارش هر ۵ دقیقه است"""
    while True:
        time.sleep(300) # ۵ دقیقه صبر می‌کند
        if found_buffer:
            report_text = "\n".join(found_buffer)
            send_telegram_file(report_text)
            found_buffer.clear() # خالی کردن لیست برای ۵ دقیقه بعدی

def recovery_worker():
    mnemo = mnemonic.Mnemonic("english")
    words_list = mnemo.wordlist
    
    while True:
        stats["total"] += 1
        phrase = " ".join(random.sample(words_list, 12))
        
        if mnemo.check(phrase):
            stats["valid"] += 1
            try:
                acct = Account.from_mnemonic(phrase)
                addr = acct.address.lower()
                
                # اضافه کردن به لیست گزارش ۵ دقیقه‌ای
                entry = f"Phrase: {phrase} | Addr: {addr}"
                found_buffer.append(entry)
                
                # چک کردن فوری هدف اصلی (اگر پیدا شد معطل ۵ دقیقه نمی‌ماند)
                if addr in [a.lower() for a in TARGET_ADDRESSES]:
                    urgent_msg = f"🎯 پیدا شد!!!\n{entry}"
                    requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": urgent_msg})
            except: continue

@app.route('/')
def index():
    return f"Status: Running... Total: {stats['total']} | Valid: {stats['valid']}"

if __name__ == "__main__":
    # شروع ورکر جستجو
    threading.Thread(target=recovery_worker, daemon=True).start()
    # شروع گزارشگر ۵ دقیقه‌ای
    threading.Thread(target=reporter_thread, daemon=True).start()
    # اجرای وب سرور
    app.run(host='0.0.0.0', port=8000)
