"""Conflict detection: machine overlaps, farmer double-booking, operating hours,
maintenance clashes, plus free-slot and alternative-machine suggestions."""
from datetime import date, datetime, timedelta
from flask import request, jsonify, session
import role_views

WORK_START, WORK_END = 6 * 60, 20 * 60
ACTIVE = "('Confirmed','In Progress')"
_q1 = _qa = _db = None


def _mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def _hm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def analyze_slot(equipment_id, day, start_time, end_time, farmer_id=None, mask=False, me=None, alternatives=True):
    out = dict(ok=True, hard=[], warnings=[], blocks=[], suggestions=[], alternatives=[], equipment=None)
    try:
        d = date.fromisoformat(day)
        s, e = _mins(start_time), _mins(end_time)
    except (ValueError, TypeError, AttributeError):
        out.update(ok=False, hard=["Enter a valid date, start time and end time."])
        return out
    m = _q1("SELECT id,name,icon,price,status FROM equipment WHERE id=?", (equipment_id,)) if equipment_id else None
    if not m:
        out.update(ok=False, hard=["Choose a piece of equipment to check."])
        return out
    out["equipment"] = dict(id=m["id"], name=m["name"], icon=m["icon"], price=m["price"])
    rows = _qa(f"""SELECT b.id,b.farmer_id,b.start_time,b.end_time,b.priority,f.name farmer FROM bookings b
                   JOIN farmers f ON f.id=b.farmer_id
                   WHERE b.equipment_id=? AND b.booking_date=? AND b.status IN {ACTIVE}
                   ORDER BY b.start_time""", (equipment_id, day))
    blocks = []
    for r in rows:
        label, who = (r["farmer"], r["farmer"]) if not mask else (("You", "you") if r["farmer_id"] == me else ("Booked", "another farmer"))
        blocks.append(dict(id=r["id"], start=_mins(r["start_time"]), end=_mins(r["end_time"]),
                           priority=r["priority"], farmer=label, who=who))
    out["blocks"] = blocks
    hard, warn = out["hard"], out["warnings"]
    machine_clash = False
    if d < date.today():
        hard.append("This date is in the past.")
    if s >= e:
        hard.append("End time must be later than start time.")
    elif s < WORK_START or e > WORK_END:
        hard.append(f"Outside operating hours ({_hm(WORK_START)}–{_hm(WORK_END)}).")
    if m["status"] != "Available":
        hard.append(f"{m['name']} is currently marked unavailable.")
        machine_clash = True
    if s < e:
        for b in blocks:
            if b["start"] < e and s < b["end"]:
                hard.append(f"{m['name']} is already booked {_hm(b['start'])}–{_hm(b['end'])} by {b['who']} ({b['priority']} priority).")
                machine_clash = True
        if farmer_id:
            for r in _qa(f"""SELECT b.start_time,b.end_time,e.name FROM bookings b JOIN equipment e ON e.id=b.equipment_id
                             WHERE b.farmer_id=? AND b.booking_date=? AND b.equipment_id!=? AND b.status IN {ACTIVE}""",
                         (farmer_id, day, equipment_id)):
                if _mins(r["start_time"]) < e and s < _mins(r["end_time"]):
                    hard.append(f"This farmer already has {r['name']} booked {r['start_time']}–{r['end_time']} (double booking).")
        for r in _qa("SELECT note FROM maintenance WHERE equipment_id=? AND due_date=? AND status='Pending'", (equipment_id, day)):
            warn.append(f"Maintenance is due for {m['name']} on this date: {r['note']}")
        if e - s > 10 * 60:
            warn.append("Very long booking (over 10 hours). Consider splitting it.")
    out["ok"] = not hard
    if hard and s < e:
        dur = e - s
        busy = sorted((b["start"], b["end"]) for b in blocks)
        free, cur = [], WORK_START
        for bs, be in busy:
            if bs - cur >= dur:
                free.append((cur, bs))
            cur = max(cur, be)
        if WORK_END - cur >= dur:
            free.append((cur, WORK_END))
        cand = {min(max(s, a), b - dur) for a, b in free}
        for st in sorted(cand, key=lambda x: abs(x - s))[:4]:
            out["suggestions"].append(dict(start=_hm(st), end=_hm(st + dur)))
    if alternatives and machine_clash and s < e:
        for r in _qa("""SELECT e.id,e.name,e.icon,e.price,e.location,e.phone,u.name provider FROM equipment e
                        LEFT JOIN users u ON u.id=e.owner_user_id
                        WHERE e.name=? AND e.id!=? AND e.status='Available' LIMIT 12""", (m["name"], equipment_id)):
            if not _q1(f"""SELECT 1 FROM bookings WHERE equipment_id=? AND booking_date=? AND status IN {ACTIVE}
                           AND start_time<? AND end_time>?""", (r["id"], day, end_time, start_time)):
                out["alternatives"].append(dict(id=r["id"], name=r["name"], icon=r["icon"], price=r["price"],
                                                location=r["location"] or "", phone=r["phone"] or "",
                                                provider=r["provider"] or "FarmGrid community"))
        out["alternatives"] = out["alternatives"][:3]
    return out


def _scope(kind, owner_id, farmer_id):
    if owner_id is not None:
        return {"machine": (" AND e.owner_user_id=?", (owner_id,)), "farmer": (" AND (ea.owner_user_id=? OR eb.owner_user_id=?)", (owner_id, owner_id)),
                "maint": (" AND e.owner_user_id=?", (owner_id,))}[kind]
    if farmer_id is not None:
        return {"machine": (" AND (a.farmer_id=? OR b.farmer_id=?)", (farmer_id, farmer_id)), "farmer": (" AND a.farmer_id=?", (farmer_id,)),
                "maint": (" AND b.farmer_id=?", (farmer_id,))}[kind]
    return "", ()


def schedule_health(owner_id=None, farmer_id=None):
    today = date.today().isoformat()
    overlap = f"a.booking_date=b.booking_date AND a.id<b.id AND a.start_time<b.end_time AND b.start_time<a.end_time"
    both = f"a.status IN {ACTIVE} AND b.status IN {ACTIVE} AND a.booking_date>=?"
    machine = _qa(f"""SELECT e.icon,e.name,a.booking_date d,a.start_time s1,a.end_time e1,b.start_time s2,b.end_time e2,fa.name f1,fb.name f2
                      FROM bookings a JOIN bookings b ON a.equipment_id=b.equipment_id AND {overlap}
                      JOIN equipment e ON e.id=a.equipment_id JOIN farmers fa ON fa.id=a.farmer_id JOIN farmers fb ON fb.id=b.farmer_id
                      WHERE {both}""" + _scope("machine", owner_id, farmer_id)[0], (today,) + _scope("machine", owner_id, farmer_id)[1])
    farmer = _qa(f"""SELECT f.name farmer,a.booking_date d,ea.name n1,eb.name n2,a.start_time s1,a.end_time e1,b.start_time s2,b.end_time e2
                     FROM bookings a JOIN bookings b ON a.farmer_id=b.farmer_id AND a.equipment_id!=b.equipment_id AND {overlap}
                     JOIN farmers f ON f.id=a.farmer_id JOIN equipment ea ON ea.id=a.equipment_id JOIN equipment eb ON eb.id=b.equipment_id
                     WHERE {both}""" + _scope("farmer", owner_id, farmer_id)[0], (today,) + _scope("farmer", owner_id, farmer_id)[1])
    maint = _qa(f"""SELECT e.icon,e.name,b.booking_date d,b.start_time s,b.end_time e,f.name farmer,m.note
                    FROM bookings b JOIN maintenance m ON m.equipment_id=b.equipment_id AND m.due_date=b.booking_date AND m.status='Pending'
                    JOIN equipment e ON e.id=b.equipment_id JOIN farmers f ON f.id=b.farmer_id
                    WHERE b.status IN {ACTIVE} AND b.booking_date>=?""" + _scope("maint", owner_id, farmer_id)[0], (today,) + _scope("maint", owner_id, farmer_id)[1])
    return [dict(r) for r in machine], [dict(r) for r in farmer], [dict(r) for r in maint]


PAGE = """
<div class="page-head"><div><h1>Conflict Checker</h1><p class="sub">{% if role=='owner' %}Check any slot on your own machines: overlaps, operating hours and maintenance.{% else %}Test any slot before booking: machine clashes, your own double-booking, operating hours and maintenance, with instant alternatives.{% endif %}</p></div>{% if role=='farmer' %}<a class="btn" style="white-space:nowrap" href="{{ url_for('book') }}">＋ Go to booking</a>{% else %}<a class="btn light" style="white-space:nowrap" href="{{ url_for('owner_bookings') }}">📋 Booking requests</a>{% endif %}</div>
<div class="grid2"><section class="form-card" style="max-width:none"><h2>🔍 Check a time slot</h2><p class="sub" style="margin-bottom:18px">Results update live as you change any field.</p>
{% if not items %}<div class="tip" style="margin-bottom:14px">No machines yet. Add one in <a href="{{ url_for('owner_equipment') }}"><b>My Listings</b></a> first.</div>{% endif %}<div class="form-grid">
<div class="field full"><label>{{ 'YOUR MACHINE' if role=='owner' else 'EQUIPMENT' }}</label><select id="cEq">{% for e in items %}<option value="{{ e.id }}">{{ e.icon }} {{ e.name }} · {{ e.location or 'Community' }}</option>{% endfor %}</select></div>
<input type="hidden" id="cFarmer" value="{{ me_id or '' }}">
<div class="field"><label>DATE</label><input type="date" id="cDate" min="{{ today }}" value="{{ tomorrow }}"></div>
<div class="field"><label>&nbsp;</label><div style="display:grid;grid-template-columns:1fr 1fr;gap:10px"><input type="time" id="cStart" value="09:00"><input type="time" id="cEnd" value="12:00"></div></div>
</div><div class="tip" style="margin-top:16px">Operating hours 06:00–20:00. A slot is blocked if it overlaps a confirmed booking for the same machine{% if role=='farmer' %}, or if you already hold another machine at that time{% endif %}. Maintenance on that date shows as a warning. {% if role=='farmer' %}Other farmers' names are never shown.{% endif %}</div></section>
<section class="panel"><div class="panel-head"><h2>Result</h2><span class="muted" id="cStamp">live</span></div><div id="cOut"><div class="empty">Checking…</div></div></section></div>

<section class="panel"><div class="panel-head"><h2>🩺 Schedule health scan</h2><span class="muted">{{ 'Bookings on your machines' if role=='owner' else 'Your upcoming bookings' }}</span></div>
<div class="stats" style="grid-template-columns:repeat(3,1fr)">
<div class="stat"><div class="stat-top">Machine overlaps <span class="stat-icon">⚠</span></div><strong style="color:{{ '#ff8177' if machine else '#c8ff62' }}">{{ machine|length }}</strong><small>Same machine, same time</small></div>
<div class="stat"><div class="stat-top">Farmer double-bookings <span class="stat-icon">👥</span></div><strong style="color:{{ '#ff8177' if farmer else '#c8ff62' }}">{{ farmer|length }}</strong><small>One farmer, two machines</small></div>
<div class="stat"><div class="stat-top">Maintenance clashes <span class="stat-icon">🔧</span></div><strong style="color:{{ '#ffbd68' if maint else '#c8ff62' }}">{{ maint|length }}</strong><small>Booked on service day</small></div></div>
{% if machine or farmer or maint %}<div class="table-wrap"><table><thead><tr><th>Type</th><th>Date</th><th>Details</th></tr></thead><tbody>
{% for r in machine %}<tr><td><span class="pill urgent">Machine overlap</span></td><td>{{ r.d }}</td><td>{{ r.icon }} {{ r.name }}: {{ r.f1 }} {{ r.s1 }}–{{ r.e1 }} vs {{ r.f2 }} {{ r.s2 }}–{{ r.e2 }}</td></tr>{% endfor %}
{% for r in farmer %}<tr><td><span class="pill urgent">Double booking</span></td><td>{{ r.d }}</td><td>{{ r.farmer }}: {{ r.n1 }} {{ r.s1 }}–{{ r.e1 }} vs {{ r.n2 }} {{ r.s2 }}–{{ r.e2 }}</td></tr>{% endfor %}
{% for r in maint %}<tr><td><span class="pill pending">Maintenance</span></td><td>{{ r.d }}</td><td>{{ r.icon }} {{ r.name }} booked by {{ r.farmer }} {{ r.s }}–{{ r.e }} · service due: {{ r.note }}</td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="tip">✅ All clear. No overlapping, double-booked or maintenance-clashing reservations were found.</div>{% endif %}</section>
<script src="/static/conflict.js"></script>
<script>FGConflict.attach({equipment:'cEq',farmer:'cFarmer',date:'cDate',start:'cStart',end:'cEnd',out:'cOut',stamp:'cStamp',bookLink:{{ 'true' if session.get('role')=='farmer' else 'false' }}});</script>
"""


def setup(app, db, query_one, query_all, page):
    global _q1, _qa, _db
    _q1, _qa, _db = query_one, query_all, db

    with db() as con:
        con.execute("CREATE INDEX IF NOT EXISTS idx_book_eq_date ON bookings(equipment_id,booking_date,status)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_book_farmer_date ON bookings(farmer_id,booking_date)")
        if con.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0:
            tm = (date.today() + timedelta(days=1)).isoformat()
            eq = {r["name"]: r["id"] for r in con.execute("SELECT MIN(id) id,name FROM equipment GROUP BY name")}
            fm = {r["phone"]: r["id"] for r in con.execute("SELECT id,phone FROM farmers")}
            now = datetime.now().isoformat(timespec="seconds")
            seed = [("Tractor", "9000000001", "08:00", "11:00", "High", "Land preparation"),
                    ("Tractor", "9000000002", "14:00", "17:00", "Normal", "Field levelling"),
                    ("Combine Harvester", "9000000003", "09:00", "13:00", "Urgent", "Harvest before rain")]
            for n, ph, s, e, pr, pu in seed:
                if n in eq and ph in fm:
                    con.execute("INSERT INTO bookings(farmer_id,equipment_id,booking_date,start_time,end_time,priority,purpose,status,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                                (fm[ph], eq[n], tm, s, e, pr, pu, "Confirmed", now))
            own = {r["name"]: r["id"] for r in con.execute("SELECT e.id,e.name FROM equipment e JOIN users u ON u.id=e.owner_user_id WHERE u.email='demo.owner@farmgrid.app'")}
            d1, d2, d3, d4 = [(date.today() + timedelta(days=n)).isoformat() for n in (1, 2, 3, 4)]
            more = [("Water Sprayer", eq, "9000000010", d1, "07:00", "09:00", "Normal", "Spray before noon"),
                    ("Tractor", own, "9000000001", d1, "13:00", "16:00", "High", "Field levelling"),
                    ("Tractor", own, "9000000010", d2, "08:00", "12:00", "Normal", "Land preparation"),
                    ("Rotary Tiller", own, "9000000010", d3, "09:00", "11:00", "High", "Soil preparation")]
            for n, src, ph, dd, s, e, pr, pu in more:
                if n in src and ph in fm:
                    con.execute("INSERT INTO bookings(farmer_id,equipment_id,booking_date,start_time,end_time,priority,purpose,status,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                                (fm[ph], src[n], dd, s, e, pr, pu, "Confirmed", now))
            if "Rotary Tiller" in own:
                con.execute("INSERT INTO maintenance(equipment_id,due_date,note) VALUES(?,?,?)", (own["Rotary Tiller"], d4, "Blade sharpening and oil check"))
            if "Seed Drill" in eq:
                con.execute("INSERT INTO maintenance(equipment_id,due_date,note) VALUES(?,?,?)", (eq["Seed Drill"], tm, "Routine inspection and oil check"))

    @app.route("/conflicts")
    def conflicts_page():
        role, uid = session.get("role"), session.get("user_id")
        if role == "owner":
            items = query_all("SELECT id,name,icon,location FROM equipment WHERE owner_user_id=? ORDER BY name,id", (uid,))
            me_id = None
            machine, farmer, maint = schedule_health(owner_id=uid)
        else:
            f = role_views.current_farmer()
            me_id = f["id"] if f else None
            items = query_all("SELECT id,name,icon,location FROM equipment WHERE status='Available' ORDER BY name,id")
            machine, farmer, maint = schedule_health(farmer_id=me_id if me_id else -1)
        today = date.today()
        return page("Conflict Checker", "conflicts", PAGE, items=items, role=role, me_id=me_id,
                    today=today.isoformat(), tomorrow=(today + timedelta(days=1)).isoformat(),
                    machine=machine, farmer=farmer, maint=maint)

    @app.route("/api/conflict-check")
    def conflict_api():
        role, eid = session.get("role"), request.args.get("equipment_id", type=int)
        me, fid, alts, mask = None, None, False, True
        if role == "farmer":
            f = role_views.current_farmer()
            me = fid = f["id"] if f else None
            alts = True
        elif role == "owner":
            e = query_one("SELECT owner_user_id FROM equipment WHERE id=?", (eid,)) if eid else None
            mask = not (e and e["owner_user_id"] == session.get("user_id"))
        return jsonify(analyze_slot(eid, request.args.get("date", ""), request.args.get("start", ""), request.args.get("end", ""),
                                    fid, mask=mask, me=me, alternatives=alts))
