import requests
import time
import asyncio
import os
from telegram import Bot
from dotenv import load_dotenv

load_dotenv()

# ============================
# CONFIGURATION
# ============================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "8693698506:AAHVjKHqkf8nxrv2YWMM0_2hTjvMrizR5Rg")
YOUR_CHAT_ID = os.getenv("YOUR_CHAT_ID", "-1003729115711")
BASE_API_URL = "https://draw.ar-lottery01.com/TrxWinGo/TrxWinGo_1M/GetHistoryIssuePage.json"
WIN_STICKER_ID = "CAACAgUAAxkBAAEQ03xpxgqlkVFyYEmGRLGw1HZxfROY4AACOBUAAtrBwFUYtq_Dq_7oMzoE" 

# Martingale Betting Steps (၁၂ ဆင့်)
BET_STEPS = [1, 2, 4, 9, 21, 48, 105, 230, 500, 1100, 2500, 5000]
current_step_index = 0

# ============================
# SMART STRATEGY ENGINE (V2 - SCORING SYSTEM)
# ============================

def determine_type(number):
    try: 
        return 'BIG' if int(number) >= 5 else 'SMALL'
    except: 
        return '?'

def get_best_prediction(history):
    """
    Advanced Weighted Strategy Engine:
    Strategy တစ်ခုချင်းစီကို Weight (အမှတ်) ပေးပြီး အမှတ်များတဲ့ဘက်ကို ရွေးပါတယ်။
    """
    if len(history) < 10: return "BIG"
    
    # နောက်ဆုံး ပွဲ ၃၀ ရဲ့ ဒေတာကို ယူမယ်
    nums = [int(i.get("number")) for i in history[:30]]
    types = [determine_type(n) for n in nums]
    
    last_res = types[0]
    score_big = 0
    score_small = 0

    # --- STRATEGY 1: TREND FOLLOWING (Dragon Trend) ---
    # နောက်ဆုံး ၃ ပွဲဆက်တိုက် တူနေရင် အဲ့ဒီ Trend အတိုင်း ထပ်လိုက်မယ်
    if types[0] == types[1] == types[2]:
        if types[0] == "BIG": score_big += 4
        else: score_small += 4

    # --- STRATEGY 2: ANTI-ZIGZAG ---
    # B-S-B-S ဖြစ်နေရင် Pattern ပြောင်းမယ့်ဘက်ကို ကြိုတွက်မယ်
    if types[0] != types[1] and types[1] != types[2]:
        if last_res == "BIG": score_small += 3
        else: score_big += 3

    # --- STRATEGY 3: RATIO ANALYSIS (Mean Reversion) ---
    # နောက်ဆုံး ၁၀ ပွဲမှာ တစ်ဖက်က အရမ်းများနေရင် ဆန့်ကျင်ဘက်ကို အမှတ်ပေးမယ်
    recent_10 = types[:10]
    big_count = recent_10.count("BIG")
    if big_count >= 7: score_small += 3
    elif big_count <= 3: score_big += 3

    # --- STRATEGY 4: REPETITION PATTERN (BB-SS) ---
    # ၂ ပွဲတစ်လှည့် Pattern ကို စစ်ဆေးခြင်း
    if len(types) >= 4:
        if types[0] == types[1] and types[2] == types[3] and types[0] != types[2]:
            if last_res == "BIG": score_small += 2
            else: score_big += 2

    # --- STRATEGY 5: MOMENTUM (Last 5) ---
    last_5 = types[:5]
    if last_5.count("BIG") > last_5.count("SMALL"):
        score_big += 1
    else:
        score_small += 1

    # Final Decision: အမှတ်အများဆုံးဘက်ကို ရွေးချယ်
    if score_big > score_small:
        return "BIG"
    elif score_small > score_big:
        return "SMALL"
    else:
        return last_res # အမှတ်တူရင် နောက်ဆုံးထွက်တဲ့အတိုင်း လိုက်မယ်

# ============================
# CORE ENGINE
# ============================

def fetch_history():
    try:
        # Cache ခဏခဏ မငြိအောင် Timestamp ထည့်ထားတယ်
        r = requests.get(f"{BASE_API_URL}?ts={int(time.time()*1000)}", timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data.get("code") == 0:
                lst = data["data"]["list"]
                lst.sort(key=lambda x: x.get("issueNumber", "0"), reverse=True)
                return lst
    except Exception as e:
        print(f"Fetch Error: {e}")
        return None

def format_msg(issue, pick, bet):
    issue_short = str(issue)[-3:]
    emoji = "🔴" if pick == "BIG" else "🟡"
    return f"{emoji} <b>TRX {issue_short} {pick} X {bet}</b> {emoji}"

async def main():
    global current_step_index
    bot = Bot(token=TELEGRAM_TOKEN)
    prev_issue = None
    last_sent_issue = None
    curr_pred = None
    
    print("🚀 Bot V2 Strategy Engine is starting...")

    while True:
        try:
            history = fetch_history()
            if not history:
                await asyncio.sleep(3)
                continue

            latest_issue = history[0].get("issueNumber")
            
            # ပထမဆုံးအကြိမ် Run လျှင်
            if prev_issue is None:
                prev_issue = latest_issue
                curr_pred = get_best_prediction(history)
                next_p = str(int(latest_issue) + 1)
                
                await bot.send_message(chat_id=YOUR_CHAT_ID, text=format_msg(next_p, curr_pred, BET_STEPS[current_step_index]), parse_mode='HTML')
                last_sent_issue = next_p
                continue

            # ပွဲအသစ် ထွက်လာသည့်အခါ
            if latest_issue != prev_issue:
                actual = determine_type(history[0].get("number"))
                
                print(f"📊 Issue: {latest_issue} | Result: {actual} | Pred: {curr_pred}")
                
                if curr_pred == actual:
                    # အနိုင်ရလျှင် Step 0 သို့ ပြန်သွား
                    current_step_index = 0
                    print(f"✅ WIN! Step reset.")
                    try: await bot.send_sticker(chat_id=YOUR_CHAT_ID, sticker=WIN_STICKER_ID)
                    except: pass
                else:
                    # ရှုံးလျှင် နောက်တစ်ဆင့်သို့ တက်
                    current_step_index = min(current_step_index + 1, len(BET_STEPS) - 1)
                    print(f"❌ LOSE! Next Step: {BET_STEPS[current_step_index]}")

                # နောက်တစ်ပွဲအတွက် Prediction အသစ်ထုတ်
                prev_issue = latest_issue
                curr_pred = get_best_prediction(history)
                next_p = str(int(latest_issue) + 1)
                
                if last_sent_issue != next_p:
                    await bot.send_message(chat_id=YOUR_CHAT_ID, text=format_msg(next_p, curr_pred, BET_STEPS[current_step_index]), parse_mode='HTML')
                    last_sent_issue = next_p
                    print(f"📤 Sent Prediction for: {next_p}")

            await asyncio.sleep(2)
        except Exception as e:
            print(f"Main Loop Error: {e}")
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
