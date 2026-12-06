import os
import sys
import time
import sqlite3
import json
from datetime import datetime, timezone, timedelta
from collections import OrderedDict

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 从 GitHub Secrets 读取密钥
API_KEYS = []
for _k in ("STEAMDT_API_KEY", "STEAMDT_API_KEY_2"):
    _v = os.getenv(_k)
    if _v:
        API_KEYS.append(_v)
if not API_KEYS:
    raise RuntimeError("missing STEAMDT_API_KEY in environment")

BASE_URL = "https://open.steamdt.com"
CST = timezone(timedelta(hours=8))
BATCH_SIZE = 100
RISE_THRESHOLD = 5.0
SINGLE_DAY_RISE_THRESHOLD = 10.0
THREE_DAY_RISE_THRESHOLD = 15.0
WEBHOOK_URL = os.getenv("DINGTALK_WEBHOOK_URL") or os.getenv("FEISHU_WEBHOOK_URL") or None
DB_PATH = os.path.join(BASE_DIR, "steamdt_prices.db")
BASE_FILE_PATH = os.path.join(BASE_DIR, "steamdt_base.json")

WATCH_LIST = {
    "Desert Eagle | Heat Treated (Factory New)": 0,
    "AK-47 | Searing Rage (Factory New)": 0,
    "Glock-18 | Shinobu (Factory New)": 0,
    "Glock-18 | Gold Toof (Factory New)": 0,
    "AK-47 | The Outsiders (Factory New)": 0,
    "USP-S | 27 (Factory New)": 0,
    "M4A4 | Turbine (Factory New)": 0,
    "P250 | Epicenter (Factory New)": 0,
    "Five-SeveN | Hybrid (Factory New)": 0,
    "Five-SeveN | Boost Protocol (Factory New)": 0,
    "M4A4 | Spider Lily (Factory New)": 0,
    "FAMAS | ZX Spectron (Factory New)": 0,
    "USP-S | Black Lotus (Factory New)": 0,
    "Galil AR | Chromatic Aberration (Factory New)": 0,
    "Desert Eagle | Trigger Discipline (Factory New)": 0,
    "Glock-18 | Clear Polymer (Factory New)": 0,
    "Glock-18 | Neo-Noir (Factory New)": 0,
    "M4A4 | Cyber Security (Factory New)": 0,
    "USP-S | Monster Mashup (Factory New)": 0,
    "AWP | Exoskeleton (Factory New)": 0,
    "Galil AR | Vandal (Factory New)": 0,
    "M4A4 | Tooth Fairy (Factory New)": 0,
    "AWP | Capillary (Factory New)": 0,
    "P2000 | Acid Etched (Factory New)": 0,
    "AK-47 | Rat Rod (Factory New)": 0,
    "FAMAS | Commemoration (Factory New)": 0,
    "Five-SeveN | Buddy (Factory New)": 0,
    "P250 | Inferno (Factory New)": 0,
    "Glock-18 | Sacrifice (Factory New)": 0,
    "FAMAS | Decommissioned (Factory New)": 0,
    "Five-SeveN | Angry Mob (Factory New)": 0,
    "AWP | Atheris (Factory New)": 0,
    "Desert Eagle | Light Rail (Factory New)": 0,
    "Tec-9 | Bamboozle (Factory New)": 0,
    "Glock-18 | Oxide Blaze (Factory New)": 0,
    "FAMAS | Eye of Athena (Factory New)": 0,
    "CZ75-Auto | Eco (Factory New)": 0,
    "Glock-18 | Warhawk (Factory New)": 0,
    "AWP | Mortis (Factory New)": 0,
    "USP-S | Cortex (Factory New)": 0,
    "MP9 | Goo (Factory New)": 0,
    "Tec-9 | Fuel Injector (Factory New)": 0,
    "Five-SeveN | Scumbria (Factory New)": 0,
    "P2000 | Imperial Dragon (Factory New)": 0,
    "M4A4 | Desolate Space (Factory New)": 0,
    "AWP | Phobos (Factory New)": 0,
    "P250 | Asiimov (Minimal Wear)": 0,
    "SSG 08 | Ghost Crusader (Factory New)": 0,
    "Galil AR | Firefight (Factory New)": 0,
    "AWP | Elite Build (Factory New)": 0,
    "Desert Eagle | Kumicho Dragon (Factory New)": 0,
    "Five-SeveN | Triumvirate (Factory New)": 0,
    "FAMAS | Valence (Factory New)": 0,
    "Tec-9 | Jambiya (Factory New)": 0,
    "SSG 08 | Necropos (Factory New)": 0,
    "AK-47 | Point Disarray (Factory New)": 0,
    "Five-SeveN | Retrobution (Factory New)": 0,
    "Tec-9 | Avalanche (Factory New)": 0,
    "MP7 | Special Delivery (Factory New)": 0,
    "P250 | Wingshot (Factory New)": 0,
    "Galil AR | Stone Cold (Factory New)": 0,
    "Glock-18 | Wraiths (Factory New)": 0,
    "AK-47 | Aquamarine Revenge (Factory New)": 0,
    "P2000 | Handgun (Factory New)": 0,
    "Galil AR | Rocket Pop (Factory New)": 0,
    "Five-SeveN | Monkey Business (Minimal Wear)": 0,
    "Galil AR | Eco (Minimal Wear)": 0,
    "Desert Eagle | Naga (Factory New)": 0,
    "MP9 | Deadly Poison (Factory New)": 0,
    "M4A1-S | Basilisk (Factory New)": 0,
    "M4A4 | Griffin (Factory New)": 0,
    "M4A4 | Bullet Rain (Factory New)": 0,
    "USP-S | Blood Tiger (Factory New)": 0,
    "SSG 08 | Dark Water (Minimal Wear)": 0,
    "Glock-18 | Steel Disruption (Factory New)": 0,
    "MP7 | Ocean Foam (Factory New)": 0,
    "P2000 | Ivory (Factory New)": 0,
    "USP-S | Caiman (Factory New)": 0,
    "P2000 | Pulse (Factory New)": 0,
    "Tec-9 | Isaac (Factory New)": 0,
    "Five-SeveN | Nightshade (Factory New)": 0,
    "Galil AR | Blue Titanium (Factory New)": 0,
    "AK-47 | Blue Laminate (Factory New)": 0,
    "FAMAS | Pulse (Factory New)": 0,
    "MP9 | Rose Iron (Factory New)": 0,
    "AWP | Graphite (Factory New)": 0,
    "M4A1-S | Bright Water (Minimal Wear)": 0,
    "MP9 | Hypnotic (Factory New)": 0,
    "M4A1-S | Blood Tiger (Factory New)": 0,
    "Five-SeveN | Case Hardened (Factory New)": 0,
    "P250 | Hive (Factory New)": 0,
    "USP-S | Serum (Factory New)": 0,
    "Tec-9 | Blue Titanium (Factory New)": 0,
    "FAMAS | Hexane (Factory New)": 0,
    "M4A1-S | Dark Water (Minimal Wear)": 0,
    "USP-S | Dark Water (Minimal Wear)": 0,
    "MP7 | Skulls (Minimal Wear)": 0,
    "Glock-18 | Dragon Tattoo (Factory New)": 0,
    "AWP | Exothermic (Factory New)": 0,
    "M4A1-S | Party Animal (Factory New)": 0,
    "USP-S | Sleeping Potion (Factory New)": 0,
    "M4A1-S | Stratosphere (Factory New)": 0,
    "AWP | Green Energy (Factory New)": 0,
    "Glock-18 | Glockingbird (Factory New)": 0,
    "M4A4 | Hellish (Factory New)": 0,
    "MP9 | Latte Rush (Factory New)": 0,
    "Glock-18 | Green Line (Factory New)": 0,
    "FAMAS | 2A2F (Factory New)": 0,
    "Glock-18 | AXIA (Factory New)": 0,
    "Five-SeveN | Heat Treated (Factory New)": 0,
    "Desert Eagle | Starcade (Factory New)": 0,
    "AWP | CMYK (Factory New)": 0,
    "AWP | LongDog (Factory New)": 0,
    "AK-47 | B the Monster (Factory New)": 0,
    "M4A4 | Eye of Horus (Factory New)": 0,
    "Glock-18 | Ramese's Reach (Factory New)": 0,
    "AK-47 | Steel Delta (Factory New)": 0,
    "AWP | Black Nile (Factory New)": 0,
    "USP-S | Desert Tactical (Factory New)": 0,
    "AK-47 | Green Laminate (Factory New)": 0,
    "Glock-18 | Red Tire (Factory New)": 0,
    "FAMAS | Faulty Wiring (Factory New)": 0,
    "AWP | Desert Hydra (Factory New)": 0,
    "Desert Eagle | Fennec Fox (Factory New)": 0,
    "USP-S | Purple DDPAT (Factory New)": 0,
    "FAMAS | CaliCamo (Factory New)": 0,
    "M4A4 | Red DDPAT (Factory New)": 0,
    "USP-S | Orange Anolis (Factory New)": 0,
    "Five-SeveN | Withered Vine (Factory New)": 0,
    "AK-47 | X-Ray (Factory New)": 0,
    "AWP | Silk Tiger (Factory New)": 0,
    "Galil AR | Phoenix Blacklight (Factory New)": 0,
    "Desert Eagle | Night Heist (Factory New)": 0,
    "MP7 | Vault Heist (Factory New)": 0,
    "Tec-9 | Phoenix Chalk (Factory New)": 0,
    "M4A1-S | Moss Quartz (Factory New)": 0,
    "USP-S | Pathfinder (Factory New)": 0,
    "FAMAS | Night Borre (Factory New)": 0,
    "AK-47 | Baroque Purple (Factory New)": 0,
    "M4A4 | Dark Blossom (Factory New)": 0,
    "PP-Bizon | Seabird (Factory New)": 0,
    "Dual Berettas | Twin Turbo (Factory New)": 0,
    "P250 | Vino Primo (Factory New)": 0,
    "M4A1-S | Control Panel (Factory New)": 0,
    "Tec-9 | Remote Control (Factory New)": 0,
    "AWP | Acheron (Factory New)": 0,
    "M4A4 | Poseidon (Factory New)": 0,
    "AWP | Sun in Leo (Factory New)": 0,
    "MP7 | Asterion (Factory New)": 0,
    "Glock-18 | Twilight Galaxy (Factory New)": 0,
    "USP-S | Para Green (Factory New)": 0,
    "P250 | Whiteout (Minimal Wear)": 0,
    "AK-47 | Hydroponic (Factory New)": 0,
    "M4A4 | Daybreak (Factory New)": 0,
    "Tec-9 | Bamboo Forest (Factory New)": 0,
    "FAMAS | Styx (Factory New)": 0,
    "Tec-9 | Toxic (Factory New)": 0,
    "Glock-18 | Reactor (Factory New)": 0,
    "USP-S | Road Rash (Factory New)": 0,
    "SSG 08 | Detour (Factory New)": 0,
    "USP-S | Royal Blue (Minimal Wear)": 0,
    "AK-47 | Emerald Pinstripe (Factory New)": 0,
    "AK-47 | Safari Mesh (Factory New)": 0,
    "Five-SeveN | Orange Peel (Factory New)": 0,
    "M4A4 | Urban DDPAT (Factory New)": 0,
    "MP9 | Hot Rod (Factory New)": 0,
    "UMP-45 | Blaze (Factory New)": 0,
    "P2000 | Granite Marbleized (Factory New)": 0,
    "M4A1-S | Boreal Forest (Factory New)": 0,
    "AWP | Safari Mesh (Factory New)": 0,
    "Desert Eagle | Mudder (Factory New)": 0,
    "FAMAS | Cyanospatter (Factory New)": 0,
    "AUG | Condemned (Factory New)": 0,
    "MP9 | Orange Peel (Factory New)": 0,
    "USP-S | Forest Leaves (Factory New)": 0,
    "Five-SeveN | Anodized Gunmetal (Factory New)": 0,
    "P2000 | Scorpion (Factory New)": 0,
    "Desert Eagle | Blaze (Factory New)": 0,
    "Tec-9 | Ossified (Factory New)": 0,
    "Dual Berettas | Anodized Navy (Factory New)": 0,
    "P2000 | Silver (Factory New)": 0,
    "Galil AR | Dusk Ruins (Factory New)": 0,
    "AUG | Carved Jade (Factory New)": 0,
    "FAMAS | Dark Water (Minimal Wear)": 0,
    "USP-S | Target Acquired (Factory New)": 0,
    "M4A4 | Global Offensive (Factory New)": 0,
    "P2000 | Dispatch (Factory New)": 0,
    "Desert Eagle | The Bronze (Factory New)": 0,
    "M4A4 | The Coalition (Factory New)": 0,
    "USP-S | Whiteout (Factory New)": 0,
    "AWP | POP AWP (Factory New)": 0,
    "Tec-9 | Safety Net (Factory New)": 0,
    "M4A1-S | Fizzy POP (Factory New)": 0,
    "Desert Eagle | Sputnik (Factory New)": 0,
}

def headers_for(key):
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

def load_base_info():
    if not os.path.exists(BASE_FILE_PATH):
        print("steamdt_base.json 不存在，尝试从云端拉取...")
        try:
            resp = requests.get(f"{BASE_URL}/open/cs2/v1/base", headers=headers_for(API_KEYS[0]), timeout=60)
            result = resp.json()
            if result.get("success"):
                with open(BASE_FILE_PATH, "w", encoding="utf-8") as f:
                    json.dump(result.get("data"), f, ensure_ascii=False)
                print("中英文对照表拉取并保存成功！")
            else:
                print(f"拉取失败: {result.get('errorMsg')}")
        except Exception as e:
            print(f"拉取异常: {e}")

def get_cn_name(market_hash_name):
    if not os.path.exists(BASE_FILE_PATH):
        return market_hash_name
    try:
        with open(BASE_FILE_PATH, "r", encoding="utf-8") as f:
            base = json.load(f)
        for item in base:
            if item.get("marketHashName") == market_hash_name:
                return item.get("name") or market_hash_name
    except Exception:
        pass
    return market_hash_name

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS price_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_hash_name TEXT NOT NULL,
            platform TEXT,
            sell_price REAL,
            bid_price REAL,
            recorded_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alert_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market_hash_name TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            alert_key TEXT NOT NULL,
            message TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn

def fetch_price_single(market_hash_name, key):
    url = f"{BASE_URL}/open/cs2/v1/price/single"
    resp = requests.get(url, headers=headers_for(key), params={"marketHashName": market_hash_name}, timeout=15)
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        raise RuntimeError(f"api error: {result.get('errorMsg')}")
    return result.get("data") or []

def fetch_price_batch(names, key):
    url = f"{BASE_URL}/open/cs2/v1/price/batch"
    resp = requests.post(url, headers=headers_for(key), json={"marketHashNames": names}, timeout=30)
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        raise RuntimeError(f"batch api error: {result.get('errorMsg')}")
    return result.get("data")

def extract_quotes(batch_data, name):
    if batch_data is None: return []
    if isinstance(batch_data, dict):
        v = batch_data.get(name)
        if isinstance(v, list): return v
        if isinstance(v, dict): return v.get("dataList") or v.get("platformList") or v.get("quotes") or []
        return []
    if isinstance(batch_data, list):
        for item in batch_data:
            if not isinstance(item, dict): continue
            if item.get("marketHashName") == name:
                dl = item.get("dataList")
                if isinstance(dl, list): return dl
                pl = item.get("platformList")
                if isinstance(pl, list): return pl
                if "sellPrice" in item: return [item]
        return []
    return []

def save_snapshots(conn, name, quotes):
    now = datetime.now(CST).isoformat(sep=" ", timespec="seconds")
    for q in quotes:
        if not isinstance(q, dict): continue
        conn.execute(
            "INSERT INTO price_snapshots (market_hash_name, platform, sell_price, bid_price, recorded_at) VALUES (?, ?, ?, ?, ?)",
            (name, q.get("platform"), q.get("sellPrice"), q.get("biddingPrice"), now),
        )
    conn.commit()

def find_best_opportunity(quotes):
    valid = [q for q in quotes if isinstance(q, dict) and isinstance(q.get("sellPrice"), (int, float)) and q["sellPrice"] > 0]
    if not valid: return None
    return min(valid, key=lambda q: q["sellPrice"])

def send_webhook_alert(message):
    if not WEBHOOK_URL: return
    try:
        if "feishu" in WEBHOOK_URL or "larksuite" in WEBHOOK_URL:
            payload = {"msg_type": "text", "content": {"text": message}}
        else:
            payload = {"msgtype": "text", "text": {"content": message}}
        requests.post(WEBHOOK_URL, json=payload, timeout=10)
    except Exception as e:
        print(f"[WARN] webhook failed: {e}")

def check_and_alert(conn):
    all_names = list(WATCH_LIST.keys())
    if not all_names: return
    batches = [all_names[i:i + BATCH_SIZE] for i in range(0, len(all_names), BATCH_SIZE)]
    plan = [(API_KEYS[i % len(API_KEYS)], i, b) for i, b in enumerate(batches)]

    last_call = {}
    for key, idx, batch in plan:
        if key in last_call:
            elapsed = time.time() - last_call[key]
            if elapsed < 61:
                time.sleep(61 - elapsed)
        try:
            data = fetch_price_batch(batch, key)
            last_call[key] = time.time()
            for name in batch:
                quotes = extract_quotes(data, name)
                save_snapshots(conn, name, quotes)
                best = find_best_opportunity(quotes)
                if best:
                    print(f"[{datetime.now(CST):%H:%M:%S}] {name}: {best['platform']} {best['sellPrice']}")
                else:
                    print(f"[{datetime.now(CST):%H:%M:%S}] {name}: no valid price")
        except Exception as e:
            last_call[key] = time.time()
            print(f"[ERROR] batch #{idx}: {e}")

def fetch_kline_hourly(name, platform="YOUPIN", limit=2160):
    url = f"{BASE_URL}/open/cs2/item/v1/kline"
    payload = {"marketHashName": name, "type": 1, "platform": platform, "limit": limit}
    resp = requests.post(url, headers=headers_for(API_KEYS[0]), json=payload, timeout=30)
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        raise RuntimeError(f"kline error: {result.get('errorMsg')}")
    data = result.get("data") or []
    if len(data) >= 2 and int(data[0][0]) > int(data[-1][0]):
        data = list(reversed(data))
    return data

def aggregate_daily(hourly):
    daily = OrderedDict()
    for row in hourly:
        ts, close = int(row[0]), row[2]
        if close is None: continue
        day = datetime.fromtimestamp(ts, CST).strftime("%Y-%m-%d")
        daily[day] = close
    return daily

def daily_changes(daily):
    items = list(daily.items())
    out = []
    for i, (day, close) in enumerate(items):
        if i == 0:
            out.append((day, close, None))
        else:
            prev = items[i - 1][1]
            pct = (close - prev) / prev * 100 if prev else None
            out.append((day, close, pct))
    return out

def already_alerted(conn, name, alert_type, key):
    row = conn.execute("SELECT 1 FROM alert_log WHERE market_hash_name=? AND alert_type=? AND alert_key=? LIMIT 1", (name, alert_type, key)).fetchone()
    return row is not None

def record_alert(conn, name, alert_type, key, message):
    conn.execute("INSERT INTO alert_log (market_hash_name, alert_type, alert_key, message, created_at) VALUES (?, ?, ?, ?, ?)",
                 (name, alert_type, key, message, datetime.now(CST).isoformat(sep=" ", timespec="seconds")))
    conn.commit()

def get_alert_price_text(name):
    try:
        best = find_best_opportunity(fetch_price_single(name, API_KEYS[0]))
        return f"{best['platform']} {best['sellPrice']}" if best else "未知"
    except Exception:
        return "未知"

def check_consecutive_rise(conn, name, platform="YOUPIN"):
    hourly = fetch_kline_hourly(name, platform=platform)
    changes = daily_changes(aggregate_daily(hourly))
    valid = [(d, c, p) for d, c, p in changes if p is not None]
    if len(valid) < 2: return

    prev_day, prev_close, prev_pct = valid[-2]
    last_day, last_close, last_pct = valid[-1]
    display_name = get_cn_name(name)

    if last_pct >= SINGLE_DAY_RISE_THRESHOLD:
        if not already_alerted(conn, name, "single_day_rise", last_day):
            cur_text = get_alert_price_text(name)
            msg = f"SteamDT alert · 单日涨幅提醒\n商品：{display_name}\n日期：{last_day}\n日涨幅：{last_pct:+.2f}%（阈值 {SINGLE_DAY_RISE_THRESHOLD}%）\n当前在售底价：{cur_text}"
            record_alert(conn, name, "single_day_rise", last_day, msg)
            send_webhook_alert(msg)
            print(f"[ALERT] {msg.replace(chr(10), ' | ')}")

    if prev_pct >= RISE_THRESHOLD and last_pct >= RISE_THRESHOLD:
        if not already_alerted(conn, name, "consecutive_daily_rise", last_day):
            cur_text = get_alert_price_text(name)
            msg = f"SteamDT alert · 连续涨幅提醒\n商品：{display_name}\n{prev_day}：{prev_pct:+.2f}%\n{last_day}：{last_pct:+.2f}%\n连续两天日涨幅均 ≥ {RISE_THRESHOLD}%\n当前在售底价：{cur_text}"
            record_alert(conn, name, "consecutive_daily_rise", last_day, msg)
            send_webhook_alert(msg)
            print(f"[ALERT] {msg.replace(chr(10), ' | ')}")

    if len(valid) >= 3:
        base_day, base_close, _ = valid[-3]
        three_day_pct = (last_close - base_close) / base_close * 100 if base_close else None
        if three_day_pct is not None and three_day_pct >= THREE_DAY_RISE_THRESHOLD:
            if not already_alerted(conn, name, "three_day_rise", last_day):
                cur_text = get_alert_price_text(name)
                msg = f"SteamDT alert · 三日涨幅提醒\n商品：{display_name}\n{base_day} 至 {last_day}\n三日累计涨幅：{three_day_pct:+.2f}%（阈值 {THREE_DAY_RISE_THRESHOLD}%）\n当前在售底价：{cur_text}"
                record_alert(conn, name, "three_day_rise", last_day, msg)
                send_webhook_alert(msg)
                print(f"[ALERT] {msg.replace(chr(10), ' | ')}")

def main():
    load_base_info() # 每次启动先尝试加载或下载基础信息
    conn = init_db()
    print(f"--- 开始运行云端单次检查: {datetime.now(CST)} ---")
    
    # 1. 检查价格
    check_and_alert(conn)
    
    # 2. 检查涨幅
    for name in WATCH_LIST:
        try:
            check_consecutive_rise(conn, name)
        except Exception:
            pass
        time.sleep(0.5)
        
    conn.close()
    print(f"--- 单次检查完成: {datetime.now(CST)} ---")

if __name__ == "__main__":
    main()
