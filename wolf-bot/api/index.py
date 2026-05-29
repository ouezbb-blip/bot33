from flask import Flask, request
import os
import json
import requests
import logging

app = Flask(__name__)

# ============================================================
# ⚙️ الإعدادات
# ============================================================

BOT_TOKEN = "8860089713:AAGFDiNlsmlTzk4LK8BxTpta1EsL6zgWPhA"
ADMIN_ID = "8553407440"
YOUR_BINANCE_ID = "1025308119"   # ← غيّر هذا إلى معرف Binance الخاص بك

DATA_DIR = "/tmp/@wolf_data"     # مهم جداً على Vercel

TG = f"https://api.telegram.org/bot{BOT_TOKEN}"

# إنشاء مجلد البيانات
os.makedirs(DATA_DIR, exist_ok=True)

# ============================================================
# 📝 Logging
# ============================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================
# أدوات الملفات
# ============================================================

def read_list(name):
    path = os.path.join(DATA_DIR, f"{name}.txt")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [x.strip() for x in f.readlines() if x.strip()]

def write_item(name, item):
    item = str(item)
    path = os.path.join(DATA_DIR, f"{name}.txt")
    if item not in read_list(name):
        with open(path, "a", encoding="utf-8") as f:
            f.write(item + "\n")

def is_vip(uid):
    return str(uid) in read_list("vip")

def is_banned(uid):
    return str(uid) in read_list("b")

# ============================================================
# Telegram Functions
# ============================================================

def send(chat_id, text, kb=None, parse_mode="HTML"):
    data = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    if kb:
        data["reply_markup"] = json.dumps(kb)
    try:
        requests.post(f"{TG}/sendMessage", json=data, timeout=10)
    except Exception as e:
        logger.error(f"Send Error: {e}")

def answer_cb(cb_id):
    try:
        requests.post(f"{TG}/answerCallbackQuery", 
                     json={"callback_query_id": cb_id}, timeout=5)
    except:
        pass

# ============================================================
# الكيبوردات
# ============================================================

def main_kb():
    return {
        "inline_keyboard": [
            [{"text": "❤️ تفاعل", "callback_data": "cr_interaction"}, 
             {"text": "🌐 أرقام", "callback_data": "cr_numbers"}],
            [{"text": "🗑 منع تصفية", "callback_data": "cr_filter"}, 
             {"text": "👍 لايكات", "callback_data": "cr_likes"}],
            [{"text": "♻️ ويب هوك", "callback_data": "cr_webhook"}],
            [{"text": "👑 VIP - 10$ مدى الحياة", "callback_data": "buy_vip"}]
        ]
    }

# ============================================================
# معالج التحديثات
# ============================================================

def handle_update(update):
    msg = update.get("message")
    cb = update.get("callback_query")

    if not msg and not cb:
        return

    user_obj = msg.get("from") if msg else cb.get("from")
    uid = str(user_obj.get("id", 0))
    chat_id = str(msg.get("chat", {}).get("id") if msg else 
                 cb.get("message", {}).get("chat", {}).get("id"))
    txt = msg.get("text", "") if msg else ""
    cbd = cb.get("data", "") if cb else ""
    name = user_obj.get("first_name", "User")

    if cb:
        answer_cb(cb.get("id"))

    # حماية الحظر
    if uid != ADMIN_ID and is_banned(uid):
        send(chat_id, "🚫 أنت محظور.")
        return

    # شراء VIP
    if cbd == "buy_vip":
        text = f"""
👑 <b>اشتراك VIP مدى الحياة</b>

💰 السعر: <b>10 دولار</b>

📍 طريقة الدفع:
أرسل 10$ إلى معرف Binance:
<b>{YOUR_BINANCE_ID}</b>

✅ بعد الدفع أرسل Transaction ID فقط
        """
        kb = {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "main"}]]}
        send(chat_id, text, kb)
        return

    # استقبال Transaction ID
    if txt and len(txt.strip()) > 10 and uid != ADMIN_ID:
        txid = txt.strip()
        send(chat_id, "✅ تم استلام Transaction ID\n⏳ جاري مراجعته من قبل الأدمن...")

        admin_text = f"""
🔔 <b>طلب VIP جديد</b>

👤 الاسم: {name}
🆔 ID: <code>{uid}</code>
🔢 TXID: <code>{txid}</code>
        """
        admin_kb = {
            "inline_keyboard": [
                [{"text": "✅ تفعيل VIP", "callback_data": f"activate_{uid}"}]
            ]
        }
        send(ADMIN_ID, admin_text, admin_kb)
        return

    # تفعيل VIP من الأدمن
    if cbd.startswith("activate_") and str(uid) == ADMIN_ID:
        target_uid = cbd.split("_")[1]
        write_item("vip", target_uid)
        send(ADMIN_ID, f"✅ تم تفعيل VIP للمستخدم: {target_uid}")
        send(target_uid, "🎉 تم تفعيل اشتراك VIP مدى الحياة بنجاح!\nيمكنك الآن استخدام كل المميزات.", main_kb())
        return

    # رسالة البداية
    if txt == "/start":
        status = "👑 VIP" if is_vip(uid) else "👤 عضو عادي"
        send(chat_id, f"مرحباً {name} 👋\n\nحسابك: {status}", main_kb())
        return

# ============================================================
# Routes
# ============================================================

@app.route("/", methods=["GET"])
def home():
    return "✅ Wolf Bot is Running Successfully on Vercel!"

@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.get_json()
    if update:
        handle_update(update)
    return "ok", 200

# ============================================================
# تشغيل (غير ضروري على Vercel لكنه موجود)
# ============================================================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)