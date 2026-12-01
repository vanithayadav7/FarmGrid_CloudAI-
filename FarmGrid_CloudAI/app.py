"""
FarmGrid - Intelligent Agricultural Resource Allocation & Smart Scheduling
Flask + SQLite demo application, combined with the CloudAI weather / GPS / voice / cloud-lab features.

Run:
    py -m pip install flask
    py -m pip install -r requirements.txt
    py app.py
Open:
    http://127.0.0.1:5050

This is a local hackathon prototype. It uses demo data and rule-based allocation;
it does not connect to live GPS, weather, payment, or sensor services.
"""

from flask import Flask, request, redirect, url_for, flash, render_template_string, session
import sqlite3
from pathlib import Path
from datetime import datetime, date, timedelta
from contextlib import contextmanager
import cloud_routes
import auth_routes
import conflict_routes
import role_views

app = Flask(__name__)
app.secret_key = "farmgrid-local-demo-change-before-deployment"
app.config["DATABASE"] = str(Path(__file__).with_name("farmgrid.db"))

EQUIPMENT_SEED = [
    ("Tractor", "Power & field preparation", "🚜", 800, "Available"),
    ("Combine Harvester", "Harvesting & grain collection", "🌾", 1500, "Available"),
    ("Rotary Tiller", "Soil preparation", "⚙️", 500, "Available"),
    ("Seed Drill", "Precision sowing", "🌱", 450, "Available"),
    ("Water Sprayer", "Crop spraying", "💧", 300, "Available"),
    ("Cultivator", "Weed control & cultivation", "🛠️", 600, "Available"),
]

@contextmanager
def db():
    conn = sqlite3.connect(app.config["DATABASE"], timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS farmers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            village TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            icon TEXT NOT NULL DEFAULT '🚜',
            price REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Available'
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            equipment_id INTEGER NOT NULL,
            booking_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'Normal',
            purpose TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Confirmed',
            created_at TEXT NOT NULL,
            FOREIGN KEY(farmer_id) REFERENCES farmers(id),
            FOREIGN KEY(equipment_id) REFERENCES equipment(id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS maintenance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipment_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            note TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            FOREIGN KEY(equipment_id) REFERENCES equipment(id)
        )""")
        count = con.execute("SELECT COUNT(*) n FROM equipment").fetchone()["n"]
        if count == 0:
            con.executemany(
                "INSERT INTO equipment(name,description,icon,price,status) VALUES(?,?,?,?,?)",
                EQUIPMENT_SEED
            )
        farmer_count = con.execute("SELECT COUNT(*) n FROM farmers").fetchone()["n"]
        if farmer_count == 0:
            demo = [
                ("Ananya", "9000000001", "Hunsur"),
                ("Ravi Kumar", "9000000002", "Mysuru"),
                ("Meena", "9000000003", "Nanjangud"),
            ]
            for item in demo:
                con.execute(
                    "INSERT OR IGNORE INTO farmers(name,phone,village,created_at) VALUES(?,?,?,?)",
                    (*item, datetime.now().isoformat(timespec="seconds"))
                )

def query_one(sql, args=()):
    with db() as con:
        return con.execute(sql, args).fetchone()

def query_all(sql, args=()):
    with db() as con:
        return con.execute(sql, args).fetchall()

def priority_rank(value):
    return {"Urgent": 0, "High": 1, "Normal": 2}.get(value, 2)

def find_conflict(equipment_id, booking_date, start_time, end_time, exclude_id=None):
    sql = """SELECT id FROM bookings
             WHERE equipment_id=? AND booking_date=?
             AND status IN ('Confirmed','In Progress')
             AND start_time < ? AND end_time > ?"""
    args = [equipment_id, booking_date, end_time, start_time]
    if exclude_id:
        sql += " AND id != ?"
        args.append(exclude_id)
    return query_one(sql, args)

BASE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} · FarmGrid</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;800&display=swap" rel="stylesheet">
<style>

:root{
 --forest:#102f25;--forest2:#174a35;--leaf:#2d7650;--lime:#d7f58b;
 --ink:#17251e;--muted:#77867d;--line:#e5ece5;--paper:#f1f5ef;
 --white:#fff;--orange:#f0a65c;--red:#d9685c;
 --shadow:0 18px 48px rgba(20,48,33,.075);
}
*{box-sizing:border-box}
body{margin:0;background:
 radial-gradient(circle at 82% 4%,rgba(215,245,139,.16),transparent 25%),
 linear-gradient(135deg,#f4f7f2,#edf3ed);color:var(--ink);
 font-family:'DM Sans',sans-serif}
a{text-decoration:none;color:inherit}
.shell{display:flex;min-height:100vh}
.sidebar{width:258px;background:linear-gradient(165deg,#102f25 0%,#0b241b 100%);
 color:#fff;padding:27px 17px;position:fixed;inset:0 auto 0 0;display:flex;
 flex-direction:column;z-index:5;box-shadow:12px 0 38px rgba(9,32,22,.12)}
.brand{display:flex;align-items:center;gap:12px;padding:3px 9px 35px}
.brand-mark{height:46px;width:46px;border-radius:16px;background:linear-gradient(145deg,#e3ff9f,#bce86b);
 display:grid;place-items:center;color:var(--forest);font-size:25px;box-shadow:0 8px 22px #c9ef7540}
.brand strong{font:800 21px Manrope;letter-spacing:-.7px}
.brand small{display:block;color:#a9c3b4;font-size:10px;margin-top:3px;letter-spacing:1.6px;text-transform:uppercase}
.nav-label{font-size:9px;letter-spacing:2px;color:#789889;padding:13px 13px 9px;text-transform:uppercase;font-weight:800}
.nav a{display:flex;gap:13px;align-items:center;padding:12px 13px;border-radius:13px;
 color:#c7d8ce;font-size:12px;font-weight:600;margin:3px 0;transition:.22s}
.nav a:hover,.nav a.active{background:linear-gradient(100deg,#ffffff20,#ffffff0a);color:white}
.nav a.active{box-shadow:inset 3px 0 var(--lime),0 8px 18px #071c1430}
.nav .ico{width:20px;text-align:center;font-size:16px}
.side-bottom{margin-top:auto;background:linear-gradient(145deg,#ffffff16,#ffffff08);
 border:1px solid #ffffff1c;border-radius:17px;padding:15px}
.side-bottom b{font-size:11px;color:#e6f4e8}
.side-bottom p{font-size:10px;line-height:1.65;color:#a9c3b4;margin:7px 0 0}
.main{margin-left:258px;width:calc(100% - 258px);padding:27px 38px 48px;max-width:1700px}
.topbar{display:flex;align-items:center;justify-content:space-between;margin-bottom:30px}
.crumb{font-size:11px;color:var(--muted);font-weight:600}
.top-right{display:flex;align-items:center;gap:11px}
.date-chip,.user-chip{background:#ffffffd9;border:1px solid var(--line);padding:9px 13px;border-radius:13px;font-size:11px;box-shadow:0 5px 15px #19392308}
.user-chip{display:flex;align-items:center;gap:8px}
.avatar{height:29px;width:29px;border-radius:10px;background:#e5f2d5;display:grid;place-items:center}
h1,h2,h3{font-family:Manrope;margin:0}
h1{font-size:30px;letter-spacing:-1.1px;font-weight:800}
h2{font-size:18px;letter-spacing:-.4px}
h3{font-size:14px}
.sub{color:var(--muted);font-size:12px;margin-top:7px;line-height:1.6}
.page-head{display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:24px;gap:12px}
.btn{border:0;border-radius:12px;padding:12px 17px;background:var(--forest);color:white;
 font:700 11px 'DM Sans';cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;
 transition:.2s;box-shadow:0 7px 18px #123b2b20}
.btn:hover{background:var(--leaf);transform:translateY(-1px)}
.btn.light{background:#edf5e9;color:var(--forest);box-shadow:none;border:1px solid #e1ebdd}
.btn.lime{background:var(--lime);color:var(--forest);box-shadow:0 8px 20px #c9ef7530}
.btn.danger{background:#fff0ee;color:#a84035;box-shadow:none}
.hero{border-radius:25px;padding:31px 34px;background:
 radial-gradient(circle at 82% 50%,#ffffff20 0 1px,transparent 2px),
 linear-gradient(112deg,#103b2a 0%,#1b6040 58%,#32754b 100%);
 color:white;position:relative;overflow:hidden;display:flex;justify-content:space-between;
 min-height:218px;box-shadow:0 20px 42px rgba(17,61,39,.18);margin-bottom:20px}
.hero:before{content:"";position:absolute;width:310px;height:310px;border:1px solid #ffffff20;
 border-radius:50%;right:6%;top:-105px;box-shadow:0 0 0 28px #ffffff08,0 0 0 58px #ffffff06}
.hero:after{content:'🌾';position:absolute;font-size:155px;right:18%;bottom:-35px;opacity:.18;transform:rotate(-13deg)}
.hero-copy{max-width:590px;position:relative;z-index:1}
.eyebrow{font-size:9px;letter-spacing:2.2px;text-transform:uppercase;color:#d8f5a2;font-weight:800}
.hero h2{font-size:29px;line-height:1.22;margin:12px 0;letter-spacing:-1px}
.hero p{font-size:12px;color:#d1e2d7;line-height:1.75;max-width:470px}
.hero .btn{margin-top:10px}
.hero-stat{align-self:center;position:relative;z-index:1;background:#ffffff17;border:1px solid #ffffff35;
 border-radius:20px;padding:20px 24px;min-width:165px;backdrop-filter:blur(8px)}
.hero-stat strong{font:800 37px Manrope;display:block;letter-spacing:-1px}
.hero-stat span{font-size:10px;color:#d3e3d8}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:15px;margin-bottom:20px}
.stat,.panel,.equipment-card,.form-card{background:#ffffffed;border:1px solid #e6ede5;border-radius:19px;box-shadow:var(--shadow)}
.stat{padding:18px 19px;position:relative;overflow:hidden;transition:.2s}
.stat:hover{transform:translateY(-3px);box-shadow:0 20px 38px #19392312}
.stat:after{content:"";position:absolute;width:75px;height:75px;border-radius:50%;background:#eaf4e4;right:-24px;bottom:-35px}
.stat-top{display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:10px;font-weight:700;letter-spacing:.2px}
.stat-icon{height:35px;width:35px;border-radius:12px;background:#edf5e8;display:grid;place-items:center;font-size:16px}
.stat strong{font:800 29px Manrope;display:block;margin-top:13px;letter-spacing:-1px}
.stat small{font-size:10px;color:#829087}
.grid2{display:grid;grid-template-columns:1.35fr 1fr;gap:18px}
.panel{padding:21px;margin-bottom:18px}
.panel-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}
.muted{color:var(--muted);font-size:10px}
.quick-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:11px}
.quick{padding:15px;border-radius:15px;background:linear-gradient(145deg,#f7faf5,#f0f6ed);
 border:1px solid #e9f0e6;transition:.2s}
.quick:hover{transform:translateY(-2px);border-color:#c9dfbd;background:#f4f9ef}
.quick b{display:block;font-size:11px;margin:8px 0 4px}
.quick span{font-size:10px;color:var(--muted);line-height:1.5}
.quick i{font-style:normal;font-size:22px}
table{border-collapse:collapse;width:100%;font-size:11px}
th{text-align:left;color:#849087;font-size:9px;text-transform:uppercase;letter-spacing:1.1px;
 padding:12px 9px;border-bottom:1px solid var(--line)}
td{padding:14px 9px;border-bottom:1px solid #f0f3ef}
tr:last-child td{border-bottom:0}
.pill{display:inline-block;padding:6px 10px;border-radius:20px;font-size:9px;font-weight:800;
 background:#eaf5e8;color:#39714b}
.pill.pending{background:#fff3df;color:#986522}
.pill.cancel{background:#fff0ee;color:#ae5148}
.pill.urgent{background:#ffe8e4;color:#b64b40}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:17px}
.equipment-card{padding:16px;transition:.23s}
.equipment-card:hover{transform:translateY(-5px);box-shadow:0 20px 42px rgba(25,57,39,.13)}
.equip-art{height:125px;border-radius:15px;background:
 radial-gradient(circle at 70% 20%,#ffffffb0,transparent 30%),
 linear-gradient(135deg,#e5f1dd,#f8f7e9);display:grid;place-items:center;font-size:61px;margin-bottom:15px}
.equip-title{display:flex;justify-content:space-between;gap:8px;align-items:center}
.equip-title b{font:700 13px Manrope}
.price{font-size:12px;font-weight:800;color:var(--forest);margin:10px 0}
.equip-card p{font-size:10px;color:var(--muted);min-height:28px}
.form-card{padding:23px;max-width:800px}
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:15px}
.field{display:flex;flex-direction:column;gap:7px}
.field.full{grid-column:1/-1}
label{font-size:9px;font-weight:800;color:#536259;letter-spacing:.8px}
input,select,textarea{border:1px solid #dfe8df;border-radius:11px;padding:12px 13px;
 font:12px 'DM Sans';background:#fbfcfa;color:var(--ink);outline:none}
input:focus,select:focus,textarea:focus{border-color:#7eae75;box-shadow:0 0 0 3px #e9f4e5}
textarea{min-height:85px;resize:vertical}
.actions{display:flex;gap:9px;margin-top:19px;flex-wrap:wrap}
.flash{padding:13px 16px;border-radius:12px;background:#eaf5e8;color:#285d3d;font-size:11px;margin-bottom:16px}
.flash.error{background:#fff0ee;color:#a64238}
.empty{padding:30px;text-align:center;color:var(--muted);font-size:11px}
.barline{height:9px;border-radius:10px;background:#edf2ec;overflow:hidden;margin:8px 0 15px}
.barline span{display:block;height:100%;background:linear-gradient(90deg,#6ca66a,#c4e87a);border-radius:10px}
.tip{background:linear-gradient(135deg,#f0f6eb,#f8faef);border:1px solid #e8f0e2;
 border-radius:14px;padding:15px;font-size:10px;line-height:1.7;color:#49634e}
.shop-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:15px}.shop-card{padding:18px;border:1px solid #31543e;border-radius:16px;background:#10291e}.shop-card h3{margin:10px 0}.shop-meta{font-size:11px;color:#a9c4b2;line-height:1.8}.footer{text-align:center;color:#9aa69e;font-size:9px;margin-top:32px;letter-spacing:1px}
@media(max-width:1100px){.stats{grid-template-columns:repeat(2,1fr)}.cards{grid-template-columns:repeat(2,1fr)}}
@media(max-width:760px){.sidebar{width:68px;padding:18px 8px}.brand{padding:2px 5px 25px}
.brand strong,.brand small,.nav-label,.nav a span:not(.ico),.side-bottom{display:none}
.brand-mark{height:43px;width:43px}.nav a{justify-content:center;padding:12px 5px}
.nav .ico{font-size:18px}.main{margin-left:68px;width:calc(100% - 68px);padding:19px 14px}
.topbar{margin-bottom:20px}.date-chip{display:none}.hero{padding:21px;min-height:0}
.hero h2{font-size:21px}.hero-stat{display:none}.grid2{grid-template-columns:1fr}
.cards{grid-template-columns:1fr}.page-head{align-items:flex-start;flex-direction:column}
h1{font-size:24px}.form-grid{grid-template-columns:1fr}.field.full{grid-column:auto}
.table-wrap{overflow-x:auto}.table-wrap table{min-width:570px}}


/* FARMGRID COMMAND EDITION — visual redesign */
:root{
 --forest:#071b14;--forest2:#0c2b1e;--leaf:#1e9b61;--lime:#c8ff62;
 --ink:#f1f7f2;--muted:#9db4a6;--line:#244535;--paper:#071b14;
 --white:#10291e;--orange:#ffbd68;--red:#ff8177;
 --shadow:0 18px 50px rgba(0,0,0,.24);
}
html{background:#071b14}
body{
 margin:0;color:var(--ink);
 background:
 radial-gradient(ellipse at 78% 0%,rgba(77,190,112,.17),transparent 34%),
 radial-gradient(ellipse at 12% 88%,rgba(200,255,98,.07),transparent 28%),
 #071b14;
 font-family:'DM Sans',sans-serif;
}
.sidebar{
 width:270px;padding:29px 18px;background:linear-gradient(180deg,#0b2a1e,#06170f);
 border-right:1px solid #244535;box-shadow:14px 0 45px #0005;
}
.brand{padding-bottom:42px}
.brand-mark{border-radius:15px;background:linear-gradient(145deg,#dcff9c,#8fe34d);box-shadow:0 0 28px #b6f65c35}
.brand strong{font-size:23px}
.nav-label{color:#7eaa91}
.nav a{color:#b5cdbd;padding:13px 14px;border:1px solid transparent;font-size:12px}
.nav a:hover,.nav a.active{background:linear-gradient(100deg,#1d563b,#103321);border-color:#376a4c;color:#f7fff8}
.nav a.active{box-shadow:inset 3px 0 var(--lime),0 8px 25px #0003}
.side-bottom{background:linear-gradient(145deg,#153d2a,#0c281c);border-color:#31583f}
.side-bottom b{color:#eaffd6}
.side-bottom p{color:#a4c2ae}
.main{padding:30px 42px 55px;max-width:none}
.topbar{padding:12px 0 22px;border-bottom:1px solid #1b3a2a;margin-bottom:30px}
.crumb{color:#9db8a7}
.date-chip,.user-chip{background:#10291e;border-color:#294a37;color:#e9f4eb;box-shadow:0 8px 22px #0002}
.avatar{background:#d8f6a8}
h1{font-size:34px;color:#f5fff7;letter-spacing:-1.4px}
h2{color:#f1fff3}
h3{color:#e9f5ec}
.sub,.muted{color:#9db4a6}
.hero{
 min-height:255px;padding:38px 40px;border:1px solid #3e7650;
 background:
 radial-gradient(circle at 83% 36%,#d8ff8e1b 0 2px,transparent 3px),
 radial-gradient(ellipse at 88% 10%,#8bdb6b35,transparent 38%),
 linear-gradient(112deg,#103d29 0%,#17623c 53%,#1b8050 100%);
 box-shadow:0 25px 70px #0005;margin-bottom:22px;
}
.hero:before{width:390px;height:390px;right:2%;top:-140px;border-color:#d7ff9d30;box-shadow:0 0 0 34px #ffffff08,0 0 0 72px #ffffff05}
.hero:after{font-size:190px;right:17%;bottom:-48px;opacity:.22}
.hero h2{font-size:34px;line-height:1.18;max-width:600px}
.hero p{font-size:13px;color:#d7eadc;max-width:520px}
.eyebrow{color:#dfff9f}
.hero-stat{background:#071e14a8;border-color:#c8ff6240;box-shadow:0 14px 35px #00190d55}
.hero-stat strong{color:#d7ff91;font-size:44px}
.btn{background:linear-gradient(135deg,#bdf56c,#d9ff9b);color:#102918;box-shadow:0 9px 25px #b6ef5b28;font-size:12px}
.btn:hover{background:#e1ffb0;color:#102918}
.btn.light{background:#183a29;color:#d9f0df;border-color:#315941}
.btn.danger{background:#4a211e;color:#ffb7ae}
.stats{gap:16px;margin-bottom:22px}
.stat,.panel,.equipment-card,.form-card{
 background:linear-gradient(145deg,#112e21,#0d261b);
 border:1px solid #244735;box-shadow:0 16px 38px #0003;
}
.stat{padding:21px 22px;border-radius:20px}
.stat:hover{border-color:#5b8a51;box-shadow:0 20px 45px #0005}
.stat-top{color:#a9c4b2}
.stat-icon{background:#1d422c;color:#d9ff9b}
.stat strong{color:#f5fff5;font-size:34px}
.stat small{color:#8faa99}
.panel{padding:23px;border-radius:20px}
.panel-head{margin-bottom:20px}
.quick{background:linear-gradient(145deg,#183b29,#102b1e);border-color:#2c5139}
.quick:hover{background:linear-gradient(145deg,#214b32,#153725);border-color:#80b65c}
.quick b{color:#f0fff2}
.quick span{color:#a5bead}
table{color:#e6f2e9}
th{color:#89a997;border-color:#294838}
td{border-color:#1d3b2a}
.pill{background:#1d452c;color:#caff9a}
.pill.pending{background:#4b3820;color:#ffd18a}
.pill.cancel{background:#4b2623;color:#ffb5ad}
.pill.urgent{background:#552c25;color:#ffb5a9}
.equipment-card{padding:17px;border-radius:20px}
.equip-art{height:145px;background:radial-gradient(circle at 70% 20%,#ffffff30,transparent 30%),linear-gradient(135deg,#234c31,#142d20);border:1px solid #31583c}
.equip-title b{color:#f1fff2}
.equip-card p{color:#a3bbaa}
.price{color:#d6ff92}
.form-card{border-radius:21px}
label{color:#afc8b6}
input,select,textarea{background:#091e14;color:#eff9f0;border-color:#31543e}
input:focus,select:focus,textarea:focus{border-color:#a8e66b;box-shadow:0 0 0 3px #a8e66b20}
input::placeholder,textarea::placeholder{color:#789382}
.flash{background:#173e28;color:#d7ffad;border:1px solid #3d7048}
.flash.error{background:#492521;color:#ffbcb4;border-color:#784039}
.tip{background:linear-gradient(135deg,#173b28,#10291d);border-color:#31553b;color:#b9d5c0}
.barline{background:#203b2c}
.barline span{background:linear-gradient(90deg,#46bd75,#d1ff75)}
.footer{color:#6f8b79}
.empty{color:#9db4a6}
@media(max-width:760px){
 .main{padding:19px 14px 35px}
 .hero{padding:23px;min-height:0}
 .hero h2{font-size:24px}
}

.how-grid{grid-template-columns:repeat(4,1fr)}@media(max-width:1100px){.how-grid{grid-template-columns:repeat(2,1fr)}}@media(max-width:560px){.how-grid{grid-template-columns:1fr}}.sidebar{overflow-y:auto}.plat summary{cursor:pointer;list-style:none;font-size:9px;letter-spacing:2px;color:#789889;padding:13px;text-transform:uppercase;font-weight:800}.plat summary::-webkit-details-marker{display:none}.plat summary:before{content:"▸ "}.plat[open] summary:before{content:"▾ "}.role-badge{margin-left:10px}.user-menu{position:relative}.user-menu summary{list-style:none;cursor:pointer}.user-menu summary::-webkit-details-marker{display:none}.user-dropdown{position:absolute;right:0;top:calc(100% + 10px);z-index:20;min-width:190px;padding:14px;background:#10291e;border:1px solid #31553b;border-radius:13px;box-shadow:0 14px 35px #0008;display:grid;gap:10px}.user-dropdown small{color:#a9c4b2}.user-dropdown a{color:#d7ff91;text-decoration:none;font-size:12px;padding:7px 0}
{{ cloud_css|safe }}
</style></head>
<body><div class="shell">
<aside class="sidebar">
<a class="brand" href="{{ url_for('dashboard') }}"><span class="brand-mark">🌱</span><span><strong>FarmGrid</strong><small>Smart farm network</small></span></a>
<div class="nav-label">{{ 'Owner workspace' if session.get('role')=='owner' else 'Farmer workspace' }}</div><nav class="nav">
<a class="{{ 'active' if active=='dashboard' else '' }}" href="{{ url_for('dashboard') }}"><span class="ico">▦</span><span>Dashboard</span></a>
{% if session.get('role')=='owner' %}
<a class="{{ 'active' if active=='owner_equipment' else '' }}" href="{{ url_for('owner_equipment') }}"><span class="ico">🚜</span><span>My Listings</span></a>
<a class="{{ 'active' if active=='owner_shop' else '' }}" href="{{ url_for('owner_shop') }}"><span class="ico">🏬</span><span>My Shop Profile</span></a>
<a class="{{ 'active' if active=='owner_bookings' else '' }}" href="{{ url_for('owner_bookings') }}"><span class="ico">📋</span><span>Booking Requests</span></a>
<a class="{{ 'active' if active=='conflicts' else '' }}" href="{{ url_for('conflicts_page') }}"><span class="ico">⚡</span><span>Conflict Checker</span></a>
<div class="nav-label">Operations</div>
<a class="{{ 'active' if active=='maintenance' else '' }}" href="{{ url_for('maintenance') }}"><span class="ico">🔧</span><span>Maintenance</span></a>
<a class="{{ 'active' if active=='analytics' else '' }}" href="{{ url_for('analytics') }}"><span class="ico">▥</span><span>Insights</span></a>
<a class="{{ 'active' if active=='weather' else '' }}" href="{{ url_for('weather_page') }}"><span class="ico">☀</span><span>Weather</span></a>
{% else %}
<a class="{{ 'active' if active=='find_equipment' else '' }}" href="{{ url_for('find_equipment') }}"><span class="ico">🔎</span><span>Find Equipment</span></a>
<a class="{{ 'active' if active=='shops' else '' }}" href="{{ url_for('fg_shops') }}"><span class="ico">🏪</span><span>Nearby Shops</span></a>
<a class="{{ 'active' if active=='book' else '' }}" href="{{ url_for('book') }}"><span class="ico">▣</span><span>Smart Booking</span></a>
<a class="{{ 'active' if active=='bookings' else '' }}" href="{{ url_for('bookings') }}"><span class="ico">◷</span><span>My Bookings</span></a>
<a class="{{ 'active' if active=='conflicts' else '' }}" href="{{ url_for('conflicts_page') }}"><span class="ico">⚡</span><span>Conflict Checker</span></a>
<a class="{{ 'active' if active=='allocation' else '' }}" href="{{ url_for('allocation') }}"><span class="ico">✧</span><span>Fair Allocation</span></a>
<div class="nav-label">Farm tools</div>
<a class="{{ 'active' if active=='weather' else '' }}" href="{{ url_for('weather_page') }}"><span class="ico">☀</span><span>Weather</span></a>
<a class="{{ 'active' if active=='gps' else '' }}" href="{{ url_for('gps_page') }}"><span class="ico">⌖</span><span>GPS Location</span></a>
<a class="{{ 'active' if active=='assistant' else '' }}" href="{{ url_for('assistant_page') }}"><span class="ico">🎙</span><span>Voice Assistant</span></a>
{% endif %}
<details class="plat" {{ 'open' if active in ['lab','cost','architecture'] else '' }}><summary>Platform · cloud demo</summary>
<a class="{{ 'active' if active=='lab' else '' }}" href="{{ url_for('lab_page') }}"><span class="ico">⌁</span><span>AI Workload Lab</span></a>
<a class="{{ 'active' if active=='cost' else '' }}" href="{{ url_for('cost_page') }}"><span class="ico">＄</span><span>Cost Analysis</span></a>
<a class="{{ 'active' if active=='architecture' else '' }}" href="{{ url_for('architecture_page') }}"><span class="ico">▦</span><span>Architecture</span></a></details></nav><div class="side-bottom"><b>👤 {{ session.get("name", "FarmGrid User") }}</b><p>{{ session.get("role", "member")|title }} workspace</p><b>🌍 Share resources. Grow together.</b><p>Coordinate equipment access and reduce idle time with one connected farm workspace.</p><p><a href="{{ url_for('fg_logout') }}">↪ Sign out</a></p></div>
</aside>
<main class="main"><header class="topbar"><div class="crumb">FarmGrid <span style="color:#b5c1b8">/</span> {{ title }} <span class="pill role-badge">{{ '🚜 Owner' if session.get('role')=='owner' else '👨‍🌾 Farmer' }}</span></div><div class="top-right"><div class="date-chip">📅 {{ today_label }}</div><details class="user-menu"><summary class="user-chip"><span class="avatar">👤</span><b>{{ session.get("name", "FarmGrid User") }}</b><span>⌄</span></summary><div class="user-dropdown"><b>{{ session.get("name", "FarmGrid User") }}</b><small>{{ session.get("role", "member")|title }} account</small><a href="{{ url_for('dashboard') }}">▦ My Dashboard</a><a href="{{ url_for('fg_logout') }}">↪ Sign out</a></div></details></div></header>
{% with messages=get_flashed_messages(with_categories=true) %}{% for category,message in messages %}<div class="flash {{ 'error' if category=='error' else '' }}">{{ message }}</div>{% endfor %}{% endwith %}
{{ content|safe }}
<div class="footer">FARMGRID · SMART AGRICULTURAL RESOURCE NETWORK · LOCAL DEMO PROTOTYPE</div>
</main></div></body></html>
"""

_BASE_T = None
_NAV_T = None
def page(title, active, content, **kwargs):
    global _BASE_T, _NAV_T
    if _BASE_T is None:
        _BASE_T = app.jinja_env.from_string(BASE)
    return _BASE_T.render(
        session=session, url_for=url_for, get_flashed_messages=__import__("flask").get_flashed_messages, title=title, active=active, content=render_template_string(content, **kwargs),
        today_label=date.today().strftime("%d %b %Y"),
        cloud_nav='', cloud_css=cloud_routes.CSS
    )

@app.route("/")
def dashboard():
    return role_views.dashboard_view()

@app.route("/equipment")
def equipment():
    items = query_all("SELECT * FROM equipment ORDER BY id")
    content = """
    <div class="page-head"><div><h1>Equipment Hub</h1><p class="sub">A shared marketplace for essential farm machinery.</p></div><a class="btn" href="{{ url_for('book') }}">＋ Book equipment</a></div>
    <div class="cards">{% for e in items %}<article class="equipment-card"><div class="equip-art">{{ e.icon }}</div><div class="equip-title"><b>{{ e.name }}</b><span class="pill">{{ e.status }}</span></div><p>{{ e.description }}</p><div class="price">₹{{ '%.0f'|format(e.price) }} <span class="muted">/ hour · demo rate</span></div>
    {% if e.status=='Available' %}<a class="btn light" style="width:100%" href="{{ url_for('book', equipment_id=e.id) }}">Reserve time slot →</a>{% else %}<button class="btn light" style="width:100%" disabled>Currently unavailable</button>{% endif %}</article>{% endfor %}</div>
    """
    return page("Equipment Hub", "equipment", content, items=items)

@app.route("/book", methods=["GET", "POST"])
def book():
    me = role_views.current_farmer()
    if request.method == "POST":
        farmer_id = me["id"] if me else None
        equipment_id = request.form.get("equipment_id", type=int)
        booking_date = request.form.get("booking_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        priority = request.form.get("priority", "Normal")
        purpose = request.form.get("purpose", "").strip()[:250]
        farmer = query_one("SELECT id FROM farmers WHERE id=?", (farmer_id,))
        machine = query_one("SELECT id,status FROM equipment WHERE id=?", (equipment_id,))
        try:
            day = date.fromisoformat(booking_date)
            start = datetime.strptime(start_time, "%H:%M")
            end = datetime.strptime(end_time, "%H:%M")
        except (ValueError, TypeError):
            flash("Please enter a valid date and time.", "error")
            return redirect(url_for("book"))
        if not farmer or not machine:
            flash("Choose a valid farmer and equipment item.", "error")
        elif day < date.today():
            flash("Bookings cannot be created for a past date.", "error")
        elif start >= end:
            flash("End time must be later than start time.", "error")
        elif priority not in ("Normal", "High", "Urgent"):
            flash("Choose a valid priority.", "error")
        elif machine["status"] != "Available":
            flash("This equipment is marked unavailable. Choose another machine.", "error")
        elif (res := conflict_routes.analyze_slot(equipment_id, booking_date, start_time, end_time, farmer_id, mask=True, me=farmer_id, alternatives=False))["hard"]:
            flash("Conflict detected! " + " ".join(res["hard"]) + " Use the Conflict Checker to find a free slot.", "error")
        else:
            with db() as con:
                con.execute("""INSERT INTO bookings
                    (farmer_id,equipment_id,booking_date,start_time,end_time,priority,purpose,status,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?)""",
                    (farmer_id,equipment_id,booking_date,start_time,end_time,priority,purpose,
                     "Confirmed",datetime.now().isoformat(timespec="seconds")))
            flash("Booking confirmed! The selected equipment is reserved for this time slot." + ("  ⚠ " + " ".join(res["warnings"]) if res["warnings"] else ""))
            return redirect(url_for("bookings"))
    items = query_all("SELECT * FROM equipment WHERE status='Available' ORDER BY name")
    selected = request.args.get("equipment_id", type=int)
    content = """
    <div class="page-head"><div><h1>Smart Booking</h1><p class="sub">Reserve a machine with built-in time-conflict protection.</p></div></div>
    <div class="form-card"><h2>New equipment request</h2><p class="sub" style="margin-bottom:20px">Select the farmer, machine and required time window.</p>
    <form method="post"><div class="form-grid">
    <div class="field"><label>FARMER</label><input value="{{ me.name if me else 'No farmer profile' }}{{ ' · ' ~ me.village if me else '' }}" disabled><input type="hidden" name="farmer_id" value="{{ me.id if me else '' }}"></div>
    <div class="field"><label>EQUIPMENT</label><select name="equipment_id" required><option value="">Choose equipment</option>{% for e in items %}<option value="{{ e.id }}" {{ 'selected' if e.id==selected else '' }}>{{ e.icon }} {{ e.name }} · ₹{{ '%.0f'|format(e.price) }}/day</option>{% endfor %}</select></div>
    <div class="field"><label>BOOKING DATE</label><input type="date" name="booking_date" min="{{ today }}" value="{{ pre_date or today }}" required></div>
    <div class="field"><label>PRIORITY</label><select name="priority"><option>Normal</option><option>High</option><option>Urgent</option></select></div>
    <div class="field"><label>START TIME</label><input type="time" name="start_time" value="{{ pre_start or '08:00' }}" required></div>
    <div class="field"><label>END TIME</label><input type="time" name="end_time" value="{{ pre_end or '10:00' }}" required></div>
    <div class="field full"><label>PURPOSE / FIELD ACTIVITY</label><textarea name="purpose" placeholder="Example: Land preparation for the next crop season"></textarea></div>
    </div><div class="panel" style="margin:18px 0 0;padding:16px"><div class="panel-head" style="margin-bottom:6px"><h3>⚡ Live conflict check</h3><a class="muted" href="{{ url_for('conflicts_page') }}">Open full checker →</a></div><div id="liveCheck"></div></div><div class="actions"><button class="btn" type="submit">✓ Confirm booking</button><a class="btn light" href="{{ url_for('equipment') }}">Browse equipment</a></div></form></div>
    <script src="/static/conflict.js"></script><script>(function(){var f=document.querySelector('form[method=post]');var g=function(n){var x=f.elements[n];x.id='b_'+n;return 'b_'+n};FGConflict.attach({equipment:g('equipment_id'),farmer:g('farmer_id'),date:g('booking_date'),start:g('start_time'),end:g('end_time'),out:'liveCheck',compact:true,bookLink:false});})();</script>
    <p class="muted" style="margin-top:13px">Scheduling rule: overlaps, farmer double-bookings and slots outside 06:00–20:00 are rejected automatically.</p>
    """
    return page("Smart Booking", "book", content, me=me, items=items, selected=selected, today=date.today().isoformat(),
                pre_date=request.args.get("date"), pre_start=request.args.get("start"), pre_end=request.args.get("end"))

@app.route("/bookings")
def bookings():
    me = role_views.current_farmer()
    rows = query_all("""SELECT b.*,e.name equipment,e.icon,e.phone eq_phone,u.name provider
                        FROM bookings b JOIN equipment e ON e.id=b.equipment_id
                        LEFT JOIN users u ON u.id=e.owner_user_id
                        WHERE b.farmer_id=? ORDER BY b.booking_date DESC,b.start_time""", (me["id"] if me else -1,))
    content = """
    <div class="page-head"><div><h1>My Bookings</h1><p class="sub">Your reservations, with provider contact details.</p></div><a class="btn" href="{{ url_for('book') }}">＋ New booking</a></div>
    <section class="panel"><div class="table-wrap"><table><thead><tr><th>Ref</th><th>Equipment</th><th>Provider</th><th>Schedule</th><th>Priority</th><th>Status</th><th>Action</th></tr></thead><tbody>
    {% for b in rows %}<tr><td>#FG{{ '%04d'|format(b.id) }}</td><td>{{ b.icon }} {{ b.equipment }}</td><td>{{ b.provider or 'Community' }}{% if b.eq_phone %}<br><a class="muted" href="tel:{{ b.eq_phone }}">📞 {{ b.eq_phone }}</a>{% endif %}</td><td>{{ b.booking_date }}<br><span class="muted">{{ b.start_time }}–{{ b.end_time }}</span></td><td><span class="pill {{ 'urgent' if b.priority=='Urgent' else '' }}">{{ b.priority }}</span></td><td><span class="pill {{ 'cancel' if b.status=='Cancelled' else 'pending' if b.status=='Waiting' else '' }}">{{ b.status }}</span></td><td>{% if b.status=='Confirmed' %}<form method="post" action="{{ url_for('cancel_booking', booking_id=b.id) }}"><button class="btn danger" type="submit">Cancel</button></form>{% else %}—{% endif %}</td></tr>{% endfor %}
    </tbody></table>{% if not rows %}<div class="empty">Your booking list is empty.</div>{% endif %}</div></section>
    """
    return page("My Bookings", "bookings", content, rows=rows)

@app.post("/booking/<int:booking_id>/cancel")
def cancel_booking(booking_id):
    with db() as con:
        me = role_views.current_farmer()
        cur = con.execute("UPDATE bookings SET status='Cancelled' WHERE id=? AND status='Confirmed' AND farmer_id=?", (booking_id, me["id"] if me else -1))
    flash("Booking cancelled." if cur.rowcount else "This booking could not be cancelled.", "error" if not cur.rowcount else "success")
    return redirect(url_for("bookings"))

@app.route("/farmers", methods=["GET", "POST"])
def farmers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:80]
        phone = request.form.get("phone", "").strip()[:20]
        village = request.form.get("village", "").strip()[:80]
        if not name or not phone or not village:
            flash("Complete all farmer details.", "error")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO farmers(name,phone,village,created_at) VALUES(?,?,?,?)",
                                (name,phone,village,datetime.now().isoformat(timespec="seconds")))
                flash("Farmer added to the FarmGrid network.")
            except sqlite3.IntegrityError:
                flash("That phone number is already registered.", "error")
        return redirect(url_for("farmers"))
    rows = query_all("SELECT f.*, (SELECT COUNT(*) FROM bookings b WHERE b.farmer_id=f.id) booking_total FROM farmers f ORDER BY f.name")
    content = """
    <div class="page-head"><div><h1>Farmer Network</h1><p class="sub">Build a connected community for sharing farm resources.</p></div></div>
    <div class="grid2"><section class="form-card"><h2>Register a farmer</h2><p class="sub" style="margin-bottom:18px">Add a farmer to the shared equipment network.</p><form method="post"><div class="form-grid">
    <div class="field full"><label>FARMER NAME</label><input name="name" maxlength="80" required placeholder="Enter full name"></div>
    <div class="field"><label>PHONE NUMBER</label><input name="phone" maxlength="20" required placeholder="Contact number"></div>
    <div class="field"><label>VILLAGE / AREA</label><input name="village" maxlength="80" required placeholder="Village name"></div></div><div class="actions"><button class="btn">＋ Add farmer</button></div></form></section>
    <section class="panel"><div class="panel-head"><h2>Community principles</h2>🤝</div><div class="tip"><b>Fair access</b><br>Use transparent priority rules and visible booking schedules.</div><br><div class="tip"><b>Local collaboration</b><br>Share idle equipment with nearby farmers to reduce waiting and unnecessary purchases.</div><br><div class="tip"><b>Clear records</b><br>Keep booking and cancellation details in one place.</div></section></div>
    <section class="panel" style="margin-top:17px"><div class="panel-head"><h2>Registered farmers</h2><span class="muted">{{ rows|length }} members</span></div><div class="table-wrap"><table><thead><tr><th>Name</th><th>Village</th><th>Contact</th><th>Bookings</th><th>Member since</th></tr></thead><tbody>{% for f in rows %}<tr><td><b>{{ f.name }}</b></td><td>{{ f.village }}</td><td>{{ f.phone }}</td><td>{{ f.booking_total }}</td><td>{{ f.created_at[:10] }}</td></tr>{% endfor %}</tbody></table></div></section>
    """
    return page("Farmer Network", "farmers", content, rows=rows)

@app.route("/allocation")
def allocation():
    waiting = query_all("""SELECT b.*,f.name farmer,e.name equipment,e.icon FROM bookings b
                           JOIN farmers f ON f.id=b.farmer_id JOIN equipment e ON e.id=b.equipment_id
                           WHERE b.status='Waiting' ORDER BY b.booking_date,b.start_time""")
    upcoming = query_all("""SELECT b.*,f.name farmer,e.name equipment FROM bookings b
                            JOIN farmers f ON f.id=b.farmer_id JOIN equipment e ON e.id=b.equipment_id
                            WHERE b.status='Confirmed' AND b.booking_date>=? AND b.farmer_id=? ORDER BY b.booking_date,b.start_time LIMIT 8""",
                         (date.today().isoformat(), (role_views.current_farmer() or {"id": -1})["id"]))
    content = """
    <div class="page-head"><div><h1>Fair Allocation Engine</h1><p class="sub">A transparent priority framework for shared equipment access.</p></div><span class="pill">RULE-BASED DEMO</span></div>
    <div class="grid2"><section class="panel"><h2>Allocation policy</h2><p class="sub">The prototype ranks requests by declared farm-operation urgency.</p><br>
    <div class="quick"><b>01 · Urgent priority</b><span>Time-sensitive farm operations receive first consideration.</span></div><br>
    <div class="quick"><b>02 · High priority</b><span>Important operations are considered after urgent requests.</span></div><br>
    <div class="quick"><b>03 · Normal priority</b><span>Requests are considered in the regular queue.</span></div><br>
    <div class="tip">Fairness note: Priority labels should be supported by clear community rules. This demo does not automatically override a confirmed reservation.</div></section>
    <section class="panel"><h2>Scheduling safeguards</h2><p class="sub">How FarmGrid helps avoid booking conflicts.</p><br>
    <p style="font-size:12px">✓ Same machine cannot have overlapping confirmed time slots.</p>
    <p style="font-size:12px">✓ Date and time range are validated before saving.</p>
    <p style="font-size:12px">✓ Cancelled reservations no longer block a time slot.</p>
    <p style="font-size:12px">✓ Booking history provides a transparent record.</p></section></div>
    <section class="panel"><div class="panel-head"><h2>Your upcoming confirmed schedule</h2><span class="muted">Next reservations</span></div>
    {% if upcoming %}<div class="table-wrap"><table><thead><tr><th>Date</th><th>Equipment</th><th>Time</th><th>Priority</th></tr></thead><tbody>{% for b in upcoming %}<tr><td>{{ b.booking_date }}</td><td>{{ b.equipment }}</td><td>{{ b.start_time }}–{{ b.end_time }}</td><td><span class="pill {{ 'urgent' if b.priority=='Urgent' else '' }}">{{ b.priority }}</span></td></tr>{% endfor %}</tbody></table></div>{% else %}<div class="empty">No upcoming reservations.</div>{% endif %}</section>
    """
    return page("Fair Allocation", "allocation", content, upcoming=upcoming, waiting=waiting)

@app.route("/maintenance", methods=["GET", "POST"])
def maintenance():
    if request.method == "POST":
        equipment_id = request.form.get("equipment_id", type=int)
        due_date = request.form.get("due_date", "")
        note = request.form.get("note", "").strip()[:250]
        if not query_one("SELECT id FROM equipment WHERE id=? AND owner_user_id=?", (equipment_id, session["user_id"])) or not note:
            flash("Select equipment and enter a maintenance note.", "error")
        else:
            try:
                date.fromisoformat(due_date)
                with db() as con:
                    con.execute("INSERT INTO maintenance(equipment_id,due_date,note) VALUES(?,?,?)", (equipment_id,due_date,note))
                flash("Maintenance reminder saved.")
            except ValueError:
                flash("Enter a valid maintenance date.", "error")
        return redirect(url_for("maintenance"))
    items = query_all("SELECT * FROM equipment WHERE owner_user_id=? ORDER BY name", (session["user_id"],))
    tasks = query_all("SELECT m.*,e.name equipment,e.icon FROM maintenance m JOIN equipment e ON e.id=m.equipment_id WHERE e.owner_user_id=? ORDER BY m.due_date", (session["user_id"],))
    content = """
    <div class="page-head"><div><h1>Maintenance Hub</h1><p class="sub">Plan routine care for your own machines.</p></div></div>
    {% if not items %}<div class="tip" style="margin-bottom:16px">Add a machine in <a href="{{ url_for('owner_equipment') }}"><b>My Listings</b></a> first, then schedule its service here.</div>{% endif %}<div class="grid2"><section class="form-card"><h2>Add a service reminder</h2><p class="sub" style="margin-bottom:18px">Record a planned inspection or maintenance task.</p><form method="post"><div class="form-grid">
    <div class="field full"><label>EQUIPMENT</label><select name="equipment_id" required>{% for e in items %}<option value="{{ e.id }}">{{ e.icon }} {{ e.name }}</option>{% endfor %}</select></div>
    <div class="field full"><label>DUE DATE</label><input type="date" name="due_date" min="{{ today }}" value="{{ today }}" required></div>
    <div class="field full"><label>MAINTENANCE NOTE</label><textarea name="note" required placeholder="Example: Routine inspection and oil check"></textarea></div></div><div class="actions"><button class="btn">＋ Save reminder</button></div></form></section>
    <section class="panel"><h2>Preventive care checklist</h2><p class="sub">Suggested items to review with a qualified technician.</p><br><div class="tip">• Check service history and operator feedback.</div><br><div class="tip">• Schedule routine inspections according to the equipment manual.</div><br><div class="tip">• Mark equipment unavailable when it should not be booked.</div></section></div>
    <section class="panel" style="margin-top:17px"><div class="panel-head"><h2>Maintenance reminders</h2><span class="muted">{{ tasks|length }} records</span></div>{% if tasks %}<div class="table-wrap"><table><thead><tr><th>Equipment</th><th>Due date</th><th>Task</th><th>Status</th><th></th></tr></thead><tbody>{% for t in tasks %}<tr><td>{{ t.icon }} {{ t.equipment }}</td><td>{{ t.due_date }}</td><td>{{ t.note }}</td><td><span class="pill pending">{{ t.status }}</span></td><td><form method="post" action="{{ url_for('complete_maintenance', task_id=t.id) }}"><button class="btn light">Complete</button></form></td></tr>{% endfor %}</tbody></table></div>{% else %}<div class="empty">No maintenance reminders added yet.</div>{% endif %}</section>
    """
    return page("Maintenance Hub", "maintenance", content, items=items, tasks=tasks, today=date.today().isoformat())

@app.post("/maintenance/<int:task_id>/complete")
def complete_maintenance(task_id):
    with db() as con:
        con.execute("UPDATE maintenance SET status='Completed' WHERE id=? AND equipment_id IN (SELECT id FROM equipment WHERE owner_user_id=?)", (task_id, session["user_id"]))
    flash("Maintenance task marked completed.")
    return redirect(url_for("maintenance"))

@app.route("/analytics")
def analytics():
    uid = session["user_id"]
    base = "FROM bookings b JOIN equipment e ON e.id=b.equipment_id WHERE e.owner_user_id=?"
    total = query_one("SELECT COUNT(*) n " + base, (uid,))["n"]
    confirmed = query_one("SELECT COUNT(*) n " + base + " AND b.status='Confirmed'", (uid,))["n"]
    cancelled = query_one("SELECT COUNT(*) n " + base + " AND b.status='Cancelled'", (uid,))["n"]
    by_equipment = query_all("""SELECT e.name,e.icon,COUNT(b.id) total FROM equipment e
                                LEFT JOIN bookings b ON b.equipment_id=e.id WHERE e.owner_user_id=? GROUP BY e.id ORDER BY total DESC,e.name""", (uid,))
    max_count = max([x["total"] for x in by_equipment] or [1]) or 1
    by_priority = query_all("SELECT b.priority,COUNT(*) total " + base + " GROUP BY b.priority ORDER BY CASE b.priority WHEN 'Urgent' THEN 1 WHEN 'High' THEN 2 ELSE 3 END", (uid,))
    content = """
    <div class="page-head"><div><h1>Farm Intelligence</h1><p class="sub">Understand how farmers use and request your machines.</p></div><span class="pill">LIVE FROM LOCAL DATABASE</span></div>
    <section class="stats"><div class="stat"><div class="stat-top">Total requests <span class="stat-icon">▤</span></div><strong>{{ total }}</strong><small>All booking records</small></div>
    <div class="stat"><div class="stat-top">Confirmed <span class="stat-icon">✓</span></div><strong>{{ confirmed }}</strong><small>Active reservations</small></div>
    <div class="stat"><div class="stat-top">Cancelled <span class="stat-icon">↶</span></div><strong>{{ cancelled }}</strong><small>Cancelled records</small></div>
    <div class="stat"><div class="stat-top">My machines <span class="stat-icon">🚜</span></div><strong>{{ equip_count }}</strong><small>Listed by you</small></div></section>
    <div class="grid2"><section class="panel"><div class="panel-head"><h2>Equipment demand</h2><span class="muted">Bookings on your machines</span></div>
    {% for e in by_equipment %}<div style="display:flex;justify-content:space-between;font-size:12px"><b>{{ e.icon }} {{ e.name }}</b><span>{{ e.total }} requests</span></div><div class="barline"><span style="width:{{ (e.total/max_count*100) if max_count else 0 }}%"></span></div>{% endfor %}
    </section><section class="panel"><h2>Priority mix</h2><p class="sub">Distribution of recorded booking requests.</p><br>{% for p in by_priority %}<div style="display:flex;justify-content:space-between;font-size:12px;margin:14px 0"><span>{{ p.priority }}</span><b>{{ p.total }}</b></div>{% endfor %}<div class="tip">These insights are calculated from local demo bookings. They are not predictive forecasts or live sensor measurements.</div></section></div>
    """
    equip_count = query_one("SELECT COUNT(*) n FROM equipment WHERE owner_user_id=?", (uid,))["n"]
    return page("Farm Intelligence", "analytics", content, total=total, confirmed=confirmed, cancelled=cancelled,
                equip_count=equip_count, by_equipment=by_equipment, max_count=max_count, by_priority=by_priority)

@app.errorhandler(404)
def not_found(error):
    return page("Page not found", "", """<div class="panel"><h1>Page not found</h1><p class="sub">The page you requested does not exist.</p><a class="btn" href="/">Back to dashboard</a></div>"""), 404

cloud_routes.register(app, page, query_one)
init_db()
role_views.setup(app, db, query_one, query_all, page)
auth_routes.setup(app, db, query_one, query_all, page)
conflict_routes.setup(app, db, query_one, query_all, page)

if __name__ == "__main__":
    print("\n🌱 FarmGrid + CloudAI is running at http://127.0.0.1:5050\n")
    app.run(host="127.0.0.1", port=5050, debug=False)
