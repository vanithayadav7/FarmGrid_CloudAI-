import math, sqlite3
from datetime import datetime
from functools import wraps
from flask import request, redirect, url_for, flash, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

AUTH = r'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{title}} · FarmGrid</title><style>*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 75% 10%,#1b805055,transparent 38%),#071b14;color:#f1f7f2;font:15px Arial}.wrap{min-height:100vh;display:grid;place-items:center;padding:22px}.card{width:min(100%,1040px);display:grid;grid-template-columns:1fr 1fr;overflow:hidden;padding:0;border:1px solid #31583c;border-radius:24px;background:linear-gradient(145deg,#112e21,#0d261b);box-shadow:0 24px 70px #0008}.visual{position:relative;overflow:hidden;min-height:640px;display:flex;flex-direction:column;justify-content:flex-end;padding:38px;background:#071b14}.scene{position:absolute;inset:0;width:100%;height:100%}.visual:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 45%,#071b14e6 100%);pointer-events:none}.vtxt{position:relative;z-index:2}.chip{position:absolute;z-index:2;padding:9px 13px;border-radius:14px;background:#071b1470;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border:1px solid #c8ff6245;font-size:12px;color:#eaffd6;box-shadow:0 10px 28px #0006;animation:fl 5s ease-in-out infinite}@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-9px)}}@keyframes tw{0%,100%{opacity:.25}50%{opacity:1}}.tw{animation:tw 3s ease-in-out infinite}@keyframes sunp{0%,100%{opacity:.8}50%{opacity:1}}.sunp{animation:sunp 6s ease-in-out infinite}@keyframes dr{to{stroke-dashoffset:-48}}.dash{animation:dr 2.4s linear infinite}@keyframes drift{from{transform:translateX(-14px)}to{transform:translateX(26px)}}.tractor{animation:drift 7s ease-in-out infinite alternate}@keyframes rg{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.2);opacity:0}}.ring ellipse{transform-box:fill-box;transform-origin:center;animation:rg 2.4s ease-out infinite}.r2 ellipse{animation-delay:1.2s}@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}.bob{animation:bob 2.4s ease-in-out infinite}@media(prefers-reduced-motion:reduce){.chip,.tw,.sunp,.dash,.tractor,.ring ellipse,.bob{animation:none}}@media(max-width:760px){.chip{display:none}}.visual h2{font-size:32px;line-height:1.15;margin:0 0 12px}.visual p{color:#e0f0e2;line-height:1.6}.form-side{padding:38px}.brand{font-size:25px;font-weight:bold;color:#eaffd6;text-decoration:none}.brand span{color:#c8ff62}h1{font-size:29px;margin:24px 0 8px}.sub{color:#a9c4b2;line-height:1.6;margin:0 0 22px}label{display:block;color:#afc8b6;font-size:11px;font-weight:bold;margin:14px 0 7px}input,select{width:100%;padding:13px;border:1px solid #31543e;border-radius:11px;background:#091e14;color:#eff9f0;font-size:14px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}button,.btn{display:inline-block;text-align:center;width:100%;border:0;border-radius:11px;padding:14px;background:linear-gradient(135deg,#bdf56c,#d9ff9b);color:#102918;font-weight:bold;cursor:pointer;margin-top:20px;text-decoration:none}.flash{padding:11px;border-radius:10px;background:#173e28;color:#d7ffad;font-size:12px;margin:12px 0}.flash.error{background:#492521;color:#ffbcb4}.foot{margin-top:18px;font-size:13px;color:#a9c4b2}.foot a{color:#d7ff91}@media(max-width:760px){.card{display:block}.visual{min-height:230px;padding:24px}.visual h2{font-size:24px}.form-side{padding:24px}}@media(max-width:520px){.grid{grid-template-columns:1fr}}</style></head><body><div class="wrap"><main class="card"><section class="visual"><svg class="scene" viewBox="0 0 520 640" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#04120c"/><stop offset=".55" stop-color="#0f4a2f"/><stop offset="1" stop-color="#5fb25a"/></linearGradient>
<radialGradient id="sun"><stop offset="0" stop-color="#f4ffc4"/><stop offset=".35" stop-color="#c8ff62" stop-opacity=".55"/><stop offset="1" stop-color="#c8ff62" stop-opacity="0"/></radialGradient>
<linearGradient id="soil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d6b3f"/><stop offset="1" stop-color="#082417"/></linearGradient></defs>
<rect width="520" height="640" fill="url(#sky)"/><circle class="tw" style="animation-delay:0.00s" cx="10" cy="14" r="1.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:0.37s" cx="107" cy="67" r="1.5" fill="#eaffd6"/><circle class="tw" style="animation-delay:0.74s" cx="204" cy="120" r="2.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:1.11s" cx="301" cy="173" r="1.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:1.48s" cx="398" cy="56" r="1.5" fill="#eaffd6"/><circle class="tw" style="animation-delay:1.85s" cx="495" cy="109" r="2.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:2.22s" cx="92" cy="162" r="1.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:2.59s" cx="189" cy="45" r="1.5" fill="#eaffd6"/><circle class="tw" style="animation-delay:2.96s" cx="286" cy="98" r="2.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:0.33s" cx="383" cy="151" r="1.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:0.70s" cx="480" cy="34" r="1.5" fill="#eaffd6"/><circle class="tw" style="animation-delay:1.07s" cx="77" cy="87" r="2.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:1.44s" cx="174" cy="140" r="1.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:1.81s" cx="271" cy="23" r="1.5" fill="#eaffd6"/><circle class="tw" style="animation-delay:2.18s" cx="368" cy="76" r="2.0" fill="#eaffd6"/><circle class="tw" style="animation-delay:2.55s" cx="465" cy="129" r="1.0" fill="#eaffd6"/>
<circle class="sunp" cx="400" cy="252" r="120" fill="url(#sun)"/><circle cx="400" cy="252" r="34" fill="#efffb8"/>
<path d="M0 340V292Q70 250 150 288T300 272T460 288T520 270V340Z" fill="#146035"/>
<path d="M0 340V312Q90 284 190 310T380 304T520 314V340Z" fill="#0e4a2a"/>
<path d="M0 330H520V640H0Z" fill="url(#soil)"/>
<g stroke="#8fe34d" stroke-opacity=".38" stroke-width="1.4"><line x1="260" y1="330" x2="-360" y2="660"/><line x1="260" y1="330" x2="-296" y2="660"/><line x1="260" y1="330" x2="-232" y2="660"/><line x1="260" y1="330" x2="-168" y2="660"/><line x1="260" y1="330" x2="-104" y2="660"/><line x1="260" y1="330" x2="-40" y2="660"/><line x1="260" y1="330" x2="24" y2="660"/><line x1="260" y1="330" x2="88" y2="660"/><line x1="260" y1="330" x2="152" y2="660"/><line x1="260" y1="330" x2="216" y2="660"/><line x1="260" y1="330" x2="280" y2="660"/><line x1="260" y1="330" x2="344" y2="660"/><line x1="260" y1="330" x2="408" y2="660"/><line x1="260" y1="330" x2="472" y2="660"/><line x1="260" y1="330" x2="536" y2="660"/><line x1="260" y1="330" x2="600" y2="660"/><line x1="260" y1="330" x2="664" y2="660"/><line x1="260" y1="330" x2="728" y2="660"/><line x1="260" y1="330" x2="792" y2="660"/><line x1="260" y1="330" x2="856" y2="660"/></g><g stroke="#04170e" stroke-opacity=".55"><line x1="0" x2="520" y1="335" y2="335" stroke-width="0.95"/><line x1="0" x2="520" y1="351" y2="351" stroke-width="1.30"/><line x1="0" x2="520" y1="376" y2="376" stroke-width="1.65"/><line x1="0" x2="520" y1="412" y2="412" stroke-width="2.00"/><line x1="0" x2="520" y1="459" y2="459" stroke-width="2.35"/><line x1="0" x2="520" y1="516" y2="516" stroke-width="2.70"/><line x1="0" x2="520" y1="583" y2="583" stroke-width="3.05"/><line x1="0" x2="520" y1="660" y2="660" stroke-width="3.40"/></g>
<g transform="translate(0 -92)"><g fill="none" stroke="#c8ff62" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="3 9" class="dash"><path d="M170 478Q270 390 385 398"/><path d="M104 392Q150 430 170 470"/><path d="M104 392Q250 300 385 380" stroke-opacity=".6"/></g>
<g transform="translate(70 372)"><path d="M0 14L22 0L44 14Z" fill="#ffbd68"/><rect x="5" y="14" width="34" height="24" rx="2" fill="#f4d59a"/><rect x="17" y="22" width="10" height="16" fill="#0f4a2f"/></g>
<g class="ring"><ellipse cx="385" cy="436" rx="14" ry="5" fill="none" stroke="#c8ff62" stroke-width="2"/></g><g class="ring r2"><ellipse cx="385" cy="436" rx="14" ry="5" fill="none" stroke="#c8ff62" stroke-width="2"/></g>
<g class="bob"><path d="M385 360c-17 0-30 13-30 30 0 22 30 48 30 48s30-26 30-48c0-17-13-30-30-30z" fill="#c8ff62"/><circle cx="385" cy="390" r="11" fill="#071b14"/><path d="M379 390l4 4 8-9" stroke="#c8ff62" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>
<g transform="translate(70 452)"><g class="tractor"><circle cx="95" cy="40" r="35" fill="#08170f" stroke="#c8ff62" stroke-width="4"/><circle cx="95" cy="40" r="11" fill="#c8ff62"/><circle cx="-28" cy="58" r="19" fill="#08170f" stroke="#c8ff62" stroke-width="3"/><circle cx="-28" cy="58" r="6" fill="#c8ff62"/><rect x="-46" y="18" width="92" height="26" rx="7" fill="#c8ff62"/><rect x="40" y="-24" width="58" height="52" rx="8" fill="#8fe34d"/><rect x="50" y="-15" width="38" height="24" rx="4" fill="#d9f5ff" opacity=".85"/><rect x="-32" y="-2" width="6" height="22" fill="#e6ffb3"/><rect x="-60" y="44" width="40" height="6" rx="3" fill="#e6ffb3" opacity=".7"/></g></g>
</g><rect y="330" width="520" height="310" fill="#04120c" opacity=".0"/></svg><div class="chip" style="top:34px;left:26px">🚜 Tractor ready · <b>0.5 km</b> away</div><div class="chip" style="top:104px;right:24px;animation-delay:-1.6s">✅ No booking conflicts</div><div class="chip" style="top:182px;left:34px;animation-delay:-3s">☀️ 31°C · great for field work</div><div class="vtxt"><div style="font-weight:bold;letter-spacing:3px;font-size:11px">SMART FARM NETWORK</div><h2>Grow together.<br>Farm smarter.</h2><p>Find trusted equipment, book clash-free time slots and connect with local providers, all in one smart farm network.</p></div></section><section class="form-side"><a class="brand" href="/">🌱 Farm<span>Grid</span></a>{% with messages=get_flashed_messages(with_categories=true) %}{% for c,m in messages %}<div class="flash {{'error' if c=='error' else ''}}">{{m}}</div>{% endfor %}{% endwith %}{{content|safe}}</section></main></div></body></html>'''

def setup(app, db, query_one, query_all, page):
    def ensure():
        with db() as con:
            con.execute('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT NOT NULL UNIQUE COLLATE NOCASE,phone TEXT NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('farmer','owner')),village TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL)''')
            con.execute('''CREATE TABLE IF NOT EXISTS shops(id INTEGER PRIMARY KEY AUTOINCREMENT,owner_user_id INTEGER NOT NULL,shop_name TEXT NOT NULL,contact_name TEXT NOT NULL,phone TEXT NOT NULL,address TEXT NOT NULL,village TEXT NOT NULL,equipment_types TEXT NOT NULL,latitude REAL,longitude REAL,created_at TEXT NOT NULL,FOREIGN KEY(owner_user_id) REFERENCES users(id))''')
            cols={r['name'] for r in con.execute('PRAGMA table_info(equipment)').fetchall()}
            for c,d in {'owner_user_id':'INTEGER','location':"TEXT NOT NULL DEFAULT ''",'phone':"TEXT NOT NULL DEFAULT ''"}.items():
                if c not in cols: con.execute(f'ALTER TABLE equipment ADD COLUMN {c} {d}')
    ensure()
    def seed_demo():
        now=datetime.now().isoformat(timespec='seconds')
        with db() as con:
            if con.execute("SELECT 1 FROM users WHERE email='demo.owner@farmgrid.app'").fetchone(): return
            pw=generate_password_hash('demo12345')
            con.execute("INSERT INTO users(name,email,phone,password_hash,role,village,created_at) VALUES(?,?,?,?,?,?,?)",('Demo Farmer','demo.farmer@farmgrid.app','9000000010',pw,'farmer','Davanagere',now))
            con.execute("INSERT OR IGNORE INTO farmers(name,phone,village,created_at) VALUES(?,?,?,?)",('Demo Farmer','9000000010','Davanagere',now))
            shops=[('Demo Owner','demo.owner@farmgrid.app','9845000001','Sri Basaveshwara Agro Tools','MG Road, Davanagere','Davanagere','Tractor, Rotary Tiller, Cultivator',14.4644,75.9218,[('Tractor','Mahindra 575 DI with trailer','🚜',900),('Rotary Tiller','7-ft tiller, tractor mounted','⚙️',550)]),
                   ('Mallesh K','mallesh@farmgrid.app','9845000002','Malnad Farm Machinery','Station Road, Harihar','Harihar','Combine Harvester, Seed Drill',14.5122,75.8070,[('Combine Harvester','Paddy and maize harvester with driver','🌾',1600),('Seed Drill','9-row precision seed drill','🌱',450)]),
                   ('Geetha R','geetha@farmgrid.app','9845000003','Tungabhadra Sprayers & Pumps','Main Bazaar, Honnali','Honnali','Water Sprayer, Seed Drill, Tractor',14.2400,75.6580,[('Water Sprayer','Tractor-mounted boom sprayer','💧',320),('Tractor','Swaraj 744 FE','🚜',800)]),
                   ('Basavaraj P','basavaraj@farmgrid.app','9845000004','Chitradurga Agri Rentals','Bangalore Road, Chitradurga','Chitradurga','Tractor, Combine Harvester, Water Sprayer, Cultivator',14.2306,76.3985,[('Cultivator','9-tine heavy cultivator','🛠️',600),('Combine Harvester','Self-propelled harvester','🌾',1500)])]
            for nm,em,ph,sn,addr,vil,types,la,lo,eqs in shops:
                uid=con.execute("INSERT INTO users(name,email,phone,password_hash,role,village,created_at) VALUES(?,?,?,?,?,?,?)",(nm,em,ph,pw,'owner',vil,now)).lastrowid
                con.execute("INSERT INTO shops(owner_user_id,shop_name,contact_name,phone,address,village,equipment_types,latitude,longitude,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(uid,sn,nm,ph,addr,vil,types,la,lo,now))
                for en,ed,ei,ep in eqs: con.execute("INSERT INTO equipment(name,description,icon,price,status,owner_user_id,location,phone) VALUES(?,?,?,?,?,?,?,?)",(en,ed,ei,ep,'Available',uid,vil,ph))
    seed_demo()
    @app.route('/demo/<role>',methods=['POST'])
    def fg_demo(role):
        email={'farmer':'demo.farmer@farmgrid.app','owner':'demo.owner@farmgrid.app'}.get(role)
        u=query_one('SELECT * FROM users WHERE email=?',(email,)) if email else None
        if not u: return redirect(url_for('fg_login'))
        session.clear(); session.update(user_id=u['id'],name=u['name'],email=u['email'],role=u['role'])
        flash('Demo mode: exploring FarmGrid as '+('a farmer' if role=='farmer' else 'an equipment owner')+'.'); return redirect(url_for('dashboard'))
    def role_required(*roles):
        def deco(fn):
            @wraps(fn)
            def inner(*a,**kw):
                if not session.get('user_id'): return redirect(url_for('fg_login',next=request.path))
                if roles and session.get('role') not in roles:
                    flash('This feature is not available for your account type.','error'); return redirect(url_for('dashboard'))
                return fn(*a,**kw)
            return inner
        return deco
    @app.before_request
    def account_gate():
        if request.endpoint not in {'fg_login','fg_register','fg_logout','fg_demo','static'} and not session.get('user_id'):
            return redirect(url_for('fg_login',next=request.path))
        if session.get('user_id'):
            if request.endpoint in {'farmers'}: return redirect(url_for('dashboard'))
            owner_only={'owner_shop','owner_equipment','owner_toggle','owner_delete','owner_bookings','owner_booking_action','maintenance','complete_maintenance','analytics'}
            farmer_only={'find_equipment','fg_shops','book','bookings','cancel_booking','allocation','assistant_page','gps_page','equipment'}
            if request.endpoint in owner_only and session.get('role')!='owner':
                flash('This page is for equipment owners.','error'); return redirect(url_for('dashboard'))
            if request.endpoint in farmer_only and session.get('role')!='farmer':
                flash('This page is for farmers.','error'); return redirect(url_for('dashboard'))
    @app.route('/login',methods=['GET','POST'])
    def fg_login():
        if session.get('user_id'): return redirect(url_for('dashboard'))
        if request.method=='POST':
            u=query_one('SELECT * FROM users WHERE email=?',(request.form.get('email','').strip().lower(),))
            if u and check_password_hash(u['password_hash'],request.form.get('password','')):
                session.clear(); session.update(user_id=u['id'],name=u['name'],email=u['email'],role=u['role'])
                flash('Welcome back, '+u['name']+'!'); next_url=request.form.get('next','')
                return redirect(next_url if next_url.startswith('/') and not next_url.startswith('//') else url_for('dashboard'))
            flash('Email or password is incorrect.','error')
        c='''<h1>Welcome back</h1><p class="sub">Sign in as a farmer or equipment owner.</p><form method="post"><input type="hidden" name="next" value="{{next}}"><label>EMAIL ADDRESS</label><input name="email" type="email" required autocomplete="username" placeholder="you@example.com"><label>PASSWORD</label><input name="password" type="password" required autocomplete="current-password" placeholder="Your password"><button>Sign in to FarmGrid →</button></form><div class="foot" style="text-align:center;margin:16px 0 4px">— or explore instantly —</div><form method="post" action="/demo/farmer"><button type="submit" style="margin-top:8px;background:#183a29;color:#d9f0df;border:1px solid #315941">👨‍🌾 Try demo as Farmer</button></form><form method="post" action="/demo/owner"><button type="submit" style="margin-top:8px;background:#183a29;color:#d9f0df;border:1px solid #315941">🚜 Try demo as Equipment Owner</button></form><div class="foot">New here? <a href="/register">Join FarmGrid</a></div>'''
        return render_template_string(AUTH,title='Login',content=render_template_string(c,next=request.args.get('next','')))
    @app.route('/register',methods=['GET','POST'])
    def fg_register():
        if session.get('user_id'): return redirect(url_for('dashboard'))
        if request.method=='POST':
            name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); phone=request.form.get('phone','').strip(); pw=request.form.get('password',''); role=request.form.get('role','farmer'); village=request.form.get('village','').strip()
            if not all((name,email,phone)) or len(pw)<8 or role not in ('farmer','owner'):
                flash('Fill all required fields. Password must be at least 8 characters.','error')
            else:
                try:
                    with db() as con:
                        cur=con.execute('INSERT INTO users(name,email,phone,password_hash,role,village,created_at) VALUES(?,?,?,?,?,?,?)',(name,email,phone,generate_password_hash(pw),role,village,datetime.now().isoformat(timespec='seconds')))
                        uid=cur.lastrowid
                        if role=='farmer': con.execute('INSERT INTO farmers(name,phone,village,created_at) VALUES(?,?,?,?)',(name,phone,village or 'Not specified',datetime.now().isoformat(timespec='seconds')))
                    session.clear(); session.update(user_id=uid,name=name,email=email,role=role); flash('Account created successfully!'); return redirect(url_for('dashboard'))
                except sqlite3.IntegrityError: flash('This email is already registered. Please sign in.','error')
        c='''<h1>Join FarmGrid</h1><p class="sub">Create your account to connect farmers and equipment providers.</p><form method="post"><div class="grid"><div><label>FULL NAME</label><input name="name" required></div><div><label>PHONE</label><input name="phone" required></div></div><label>EMAIL</label><input name="email" type="email" required><label>PASSWORD · MINIMUM 8 CHARACTERS</label><input name="password" type="password" minlength="8" required><label>JOIN AS</label><select name="role"><option value="farmer">👨‍🌾 Farmer – find and book equipment</option><option value="owner">🚜 Equipment owner – list machinery and shop</option></select><label>VILLAGE / TOWN</label><input name="village" placeholder="Davanagere"><button>Create account →</button></form><div class="foot">Already registered? <a href="/login">Sign in</a></div>'''
        return render_template_string(AUTH,title='Register',content=render_template_string(c))
    @app.route('/logout')
    def fg_logout(): session.clear(); flash('You have signed out.'); return redirect(url_for('fg_login'))
    @app.route('/find-equipment')
    @role_required('farmer')
    def find_equipment():
        term=request.args.get('q','').strip().lower(); rows=query_all("SELECT e.*,u.name owner_name FROM equipment e LEFT JOIN users u ON u.id=e.owner_user_id WHERE e.status='Available' ORDER BY e.name")
        rows=[dict(r) for r in rows if not term or term in (r['name']+' '+r['description']+' '+(r['location'] or '')).lower()]
        c='''<div class="page-head"><div><h1>Find equipment</h1><p class="sub">Search available machinery from the FarmGrid network.</p></div><a class="btn" href="{{url_for('book')}}">Book equipment</a></div><section class="panel"><form method="get" class="row"><input name="q" value="{{term}}" placeholder="Tractor, harvester, sprayer…"><button class="btn">Search</button></form></section><div class="cards">{% for e in rows %}<article class="equipment-card"><div class="equip-art">{{e.icon}}</div><h3>{{e.name}}</h3><p>{{e.description}}</p><div class="price">₹{{'%.0f'|format(e.price)}} / day</div><small>Provider: {{e.owner_name or 'FarmGrid community inventory'}}<br>{{e.location or 'Location not specified'}} {% if e.phone %}· {{e.phone}}{% endif %}</small><div class=\"actions\" style=\"margin-top:12px\">{% if session.get('role')=='farmer' %}<a class=\"btn\" href=\"{{url_for('book',equipment_id=e.id)}}\">Book now</a>{% endif %}{% if e.phone %}<a class=\"btn light\" href=\"tel:{{e.phone}}\">📞 Call</a>{% endif %}</div></article>{% else %}<section class="panel empty">No available equipment matched your search.</section>{% endfor %}</div><div class="actions"><a class="btn light" href="{{url_for('fg_shops')}}">Find nearby shops →</a></div>'''
        return page('Find Equipment','find_equipment',c,rows=rows,term=term)
    @app.route('/shops')
    @role_required('farmer')
    def fg_shops():
        eq=request.args.get('equipment','').strip().lower(); area=request.args.get('area','').strip().lower()
        try: lat=float(request.args.get('lat','')); lon=float(request.args.get('lon',''))
        except ValueError: lat=lon=None
        shops=query_all('SELECT s.*,u.name owner_name FROM shops s JOIN users u ON u.id=s.owner_user_id')
        out=[]
        for r in shops:
            d=dict(r); types=[x.strip().lower() for x in d['equipment_types'].split(',')]
            if eq and eq!='all' and not any(eq in x or x in eq for x in types): continue
            if area and area not in (d['village']+' '+d['address']).lower(): continue
            d['distance']=None
            if lat is not None and lon is not None and d['latitude'] is not None and d['longitude'] is not None:
                p=math.pi/180; a=math.sin((d['latitude']-lat)*p/2)**2+math.cos(lat*p)*math.cos(d['latitude']*p)*math.sin((d['longitude']-lon)*p/2)**2; d['distance']=6371*2*math.asin(math.sqrt(a))
            out.append(d)
        out.sort(key=lambda x:(x['distance'] is None,x['distance'] or 0,x['shop_name']))
        names=[r['name'] for r in query_all('SELECT DISTINCT name FROM equipment ORDER BY name')]
        c='''<div class="page-head"><div><h1>Nearby equipment shops</h1><p class="sub">Discover shops based on the equipment you need. Add your area or GPS for distance sorting.</p></div></div><section class="panel"><form method="get" class="form-grid"><div class="field"><label>EQUIPMENT TYPE</label><select name="equipment"><option value="all">All equipment</option>{% for n in names %}<option {{'selected' if eq==n.lower() else ''}}>{{n}}</option>{% endfor %}</select></div><div class="field"><label>VILLAGE / AREA</label><input name="area" value="{{area}}" placeholder="Davanagere"></div><input type="hidden" name="lat" id="lat" value="{{lat or ''}}"><input type="hidden" name="lon" id="lon" value="{{lon or ''}}"><div class="field full"><div class="actions"><button class="btn">Search shops</button><button class="btn light" type="button" onclick="gps()">Use my GPS</button></div><small id="gpsmsg">GPS distance appears when shops have coordinates.</small></div></form></section><div class="shop-grid">{% for s in shops %}<article class="shop-card"><span class="pill">Equipment provider</span><h3>🏪 {{s.shop_name}}</h3><div class="shop-meta">Owner: {{s.owner_name}}<br>Equipment: {{s.equipment_types}}<br>{{s.address}}, {{s.village}}<br><a href="tel:{{s.phone}}">{{s.phone}}</a><br>{% if s.distance is not none %}<b style=\"color:#d6ff92\">{{'%.1f'|format(s.distance)}} km away</b>{% else %}Distance not available{% endif %}</div><div class=\"actions\" style=\"margin-top:12px\"><a class=\"btn light\" href=\"tel:{{s.phone}}\">📞 Call</a><a class=\"btn\" target=\"_blank\" rel=\"noopener\" href=\"https://www.google.com/maps/search/?api=1&query={% if s.latitude is not none %}{{s.latitude}},{{s.longitude}}{% else %}{{(s.shop_name+' '+s.address)|urlencode}}{% endif %}\">🧭 Directions</a></div></article>{% else %}<div class="panel empty">No registered shops match this search yet. Invite local equipment owners to register.</div>{% endfor %}</div><script>function gps(){if(!navigator.geolocation){document.getElementById('gpsmsg').textContent='GPS not supported. Search by area instead.';return}document.getElementById('gpsmsg').textContent='Requesting location permission…';navigator.geolocation.getCurrentPosition(p=>{lat.value=p.coords.latitude;lon.value=p.coords.longitude;document.getElementById('gpsmsg').textContent='Location captured. Finding nearest shops…';lat.form.submit()},()=>document.getElementById('gpsmsg').textContent='GPS permission unavailable. Search by area instead.')}</script>'''
        return page('Nearby Shops','shops',c,shops=out,names=names,eq=eq,area=area,lat=lat,lon=lon)
    @app.route('/owner/shop',methods=['GET','POST'])
    @role_required('owner')
    def owner_shop():
        old=query_one('SELECT * FROM shops WHERE owner_user_id=?',(session['user_id'],))
        if request.method=='POST':
            v=[request.form.get(k,'').strip() for k in ('shop_name','contact_name','phone','address','village','equipment_types')]
            try: la=float(request.form.get('latitude') or 'nan'); lo=float(request.form.get('longitude') or 'nan')
            except ValueError: la=lo=float('nan')
            if not all(v): flash('Complete all shop details.','error')
            else:
                with db() as con:
                    if old: con.execute('UPDATE shops SET shop_name=?,contact_name=?,phone=?,address=?,village=?,equipment_types=?,latitude=?,longitude=? WHERE owner_user_id=?',(*v,la if math.isfinite(la) else None,lo if math.isfinite(lo) else None,session['user_id']))
                    else: con.execute('INSERT INTO shops(owner_user_id,shop_name,contact_name,phone,address,village,equipment_types,latitude,longitude,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(*v,la if math.isfinite(la) else None,lo if math.isfinite(lo) else None,datetime.now().isoformat(timespec='seconds')))
                flash('Shop profile saved and visible to farmers.'); return redirect(url_for('owner_shop'))
        fields=[('shop_name','SHOP NAME'),('contact_name','CONTACT PERSON'),('phone','PHONE'),('address','FULL ADDRESS'),('village','VILLAGE / TOWN'),('equipment_types','EQUIPMENT TYPES (comma separated)')]
        c='''<div class="page-head"><div><h1>My shop profile</h1><p class="sub">Register your shop so farmers can find your equipment.</p></div></div><section class="form-card"><form method="post"><div class="form-grid">{% for k,l in fields %}<div class="field {{'full' if k in ['address','equipment_types'] else ''}}"><label>{{l}}</label><input name="{{k}}" value="{{old[k] if old else ''}}" required></div>{% endfor %}<div class="field"><label>GPS LATITUDE (OPTIONAL)</label><input name="latitude" value="{{old.latitude if old and old.latitude is not none else ''}}"></div><div class="field"><label>GPS LONGITUDE (OPTIONAL)</label><input name="longitude" value="{{old.longitude if old and old.longitude is not none else ''}}"></div></div><div class="actions"><button class="btn">Save shop details</button><button type="button" class="btn light" onclick="fgLoc()">📍 Use my current location</button></div><small id="locmsg" class="muted"></small></form></section><script>function fgLoc(){var m=document.getElementById('locmsg');if(!navigator.geolocation){m.textContent='GPS not supported in this browser.';return}m.textContent='Requesting location…';navigator.geolocation.getCurrentPosition(function(p){document.getElementsByName('latitude')[0].value=p.coords.latitude.toFixed(6);document.getElementsByName('longitude')[0].value=p.coords.longitude.toFixed(6);m.textContent='Coordinates filled. Save shop details to publish them.'},function(){m.textContent='Permission denied. Enter coordinates manually.'})}</script>'''
        return page('My Shop','owner_shop',c,fields=fields,old=old)
    @app.route('/owner/equipment',methods=['GET','POST'])
    @role_required('owner')
    def owner_equipment():
        if request.method=='POST':
            name=request.form.get('name','').strip(); desc=request.form.get('description','').strip(); loc=request.form.get('location','').strip(); phone=request.form.get('phone','').strip()
            try: price=float(request.form.get('price',''))
            except ValueError: price=-1
            shop=query_one('SELECT village,phone FROM shops WHERE owner_user_id=?',(session['user_id'],))
            if shop: loc=loc or shop['village']; phone=phone or shop['phone']
            if not name or price<0: flash('Enter valid equipment details and rate.','error')
            else:
                with db() as con: con.execute('INSERT INTO equipment(name,description,icon,price,status,owner_user_id,location,phone) VALUES(?,?,?,?,?,?,?,?)',(name,desc or 'Listed by equipment owner','🚜',price,'Available',session['user_id'],loc,phone))
                flash('Equipment listing published.'); return redirect(url_for('owner_equipment'))
        items=query_all('SELECT * FROM equipment WHERE owner_user_id=? ORDER BY id DESC',(session['user_id'],))
        c='''<div class="page-head"><div><h1>My equipment listings</h1><p class="sub">Publish your machinery for farmers to discover.</p></div></div><section class="form-card"><form method="post"><div class="form-grid"><div class="field"><label>EQUIPMENT NAME</label><input name="name" required placeholder="Tractor"></div><div class="field"><label>RATE ₹ / DAY</label><input type="number" name="price" min="0" step="1" required></div><div class="field full"><label>DESCRIPTION</label><input name="description" placeholder="Machine details"></div><div class="field"><label>LOCATION</label><input name="location"></div><div class="field"><label>PHONE</label><input name="phone"></div></div><button class="btn">Publish equipment</button></form></section><section class="panel"><div class="panel-head"><h2>Your listings ({{items|length}})</h2><span class="muted">Pause hides a machine from farmers</span></div>{% if items %}<div class="table-wrap"><table><thead><tr><th>Machine</th><th>Rate</th><th>Location</th><th>Status</th><th>Actions</th></tr></thead><tbody>{% for e in items %}<tr><td>{{e.icon}} <b>{{e.name}}</b><br><span class="muted">{{e.description}}</span></td><td>₹{{'%.0f'|format(e.price)}}/day</td><td>{{e.location}}<br><span class="muted">{{e.phone}}</span></td><td><span class="pill {{'' if e.status=='Available' else 'cancel'}}">{{e.status}}</span></td><td><div class="actions" style="margin:0"><form method="post" action="{{url_for('owner_toggle',eid=e.id)}}"><button class="btn light">{{'Pause' if e.status=='Available' else 'Resume'}}</button></form><form method="post" action="{{url_for('owner_delete',eid=e.id)}}" onsubmit="return confirm('Delete this listing?')"><button class="btn danger">Delete</button></form></div></td></tr>{% endfor %}</tbody></table></div>{% else %}<p class="empty">No listings yet. Publish your first machine above.</p>{% endif %}</section>'''
        return page('My Equipment','owner_equipment',c,items=items)
    @app.post('/owner/equipment/<int:eid>/toggle')
    @role_required('owner')
    def owner_toggle(eid):
        e=query_one('SELECT status FROM equipment WHERE id=? AND owner_user_id=?',(eid,session['user_id']))
        if not e: flash('Listing not found.','error')
        else:
            new='Unavailable' if e['status']=='Available' else 'Available'
            with db() as con: con.execute('UPDATE equipment SET status=? WHERE id=?',(new,eid))
            flash('Listing is now '+new.lower()+'.')
        return redirect(url_for('owner_equipment'))
    @app.post('/owner/equipment/<int:eid>/delete')
    @role_required('owner')
    def owner_delete(eid):
        e=query_one('SELECT id FROM equipment WHERE id=? AND owner_user_id=?',(eid,session['user_id']))
        if not e: flash('Listing not found.','error')
        elif query_one('SELECT 1 FROM bookings WHERE equipment_id=?',(eid,)): flash('This machine has booking history, so it cannot be deleted. Use Pause to hide it from farmers.','error')
        else:
            with db() as con:
                con.execute('DELETE FROM maintenance WHERE equipment_id=?',(eid,)); con.execute('DELETE FROM equipment WHERE id=?',(eid,))
            flash('Listing deleted.')
        return redirect(url_for('owner_equipment'))
