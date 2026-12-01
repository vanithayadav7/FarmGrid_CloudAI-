"""Role-specific views: farmer dashboard, owner dashboard, owner booking requests."""
from datetime import date
from flask import session, redirect, url_for, flash

ACTIVE = "('Confirmed','In Progress')"
_db = _q1 = _qa = _page = None
dashboard_view = None


def current_farmer():
    uid = session.get("user_id")
    if not uid:
        return None
    return _q1("SELECT f.* FROM farmers f JOIN users u ON u.phone=f.phone WHERE u.id=?", (uid,))


FARMER_DASH = """
<section class="hero"><div class="hero-copy"><div class="eyebrow">👨‍🌾 FARMER WORKSPACE</div>
<h2>Welcome, {{ name }}.<br>Find a machine. Book it clash-free.</h2>
<p>Search equipment near you, check the schedule for conflicts, and reserve the exact slot you need.</p>
<a class="btn lime" href="{{ url_for('find_equipment') }}">🔎 Find equipment</a></div>
<div class="hero-stat"><strong>{{ avail }}</strong><span>machines ready to book</span></div></section>
<section class="stats">
<div class="stat"><div class="stat-top">My active bookings <span class="stat-icon">◷</span></div><strong>{{ mine }}</strong><small>Upcoming and in progress</small></div>
<div class="stat"><div class="stat-top">Next booking <span class="stat-icon">📅</span></div><strong style="font-size:22px;margin-top:20px">{{ nxt.booking_date if nxt else '—' }}</strong><small>{{ nxt.start_time ~ ' start' if nxt else 'Nothing scheduled yet' }}</small></div>
<div class="stat"><div class="stat-top">Machines available <span class="stat-icon">🚜</span></div><strong>{{ avail }}</strong><small>Across the network</small></div>
<div class="stat"><div class="stat-top">Shops nearby <span class="stat-icon">🏪</span></div><strong>{{ shops }}</strong><small>Registered providers</small></div></section>
<div class="grid2"><section class="panel"><div class="panel-head"><h2>My upcoming bookings</h2><a class="muted" href="{{ url_for('bookings') }}">View all →</a></div>
{% if recent %}<div class="table-wrap"><table><thead><tr><th>Equipment</th><th>Date &amp; time</th><th>Provider contact</th><th>Status</th></tr></thead><tbody>
{% for b in recent %}<tr><td><b>{{ b.icon }} {{ b.equipment }}</b></td><td>{{ b.booking_date }}<br><span class="muted">{{ b.start_time }}–{{ b.end_time }}</span></td><td>{% if b.phone %}<a href="tel:{{ b.phone }}">📞 {{ b.phone }}</a>{% else %}<span class="muted">Community</span>{% endif %}</td><td><span class="pill">{{ b.status }}</span></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">No upcoming bookings. Find a machine and reserve your first slot.</div>{% endif %}</section>
<section class="panel"><div class="panel-head"><h2>Quick actions</h2><span class="muted">Farmer tools</span></div><div class="quick-grid">
<a class="quick" href="{{ url_for('find_equipment') }}"><i>🔎</i><b>Find equipment</b><span>Search machines and daily rates</span></a>
<a class="quick" href="{{ url_for('fg_shops') }}"><i>🏪</i><b>Nearby shops</b><span>Sort by distance with GPS</span></a>
<a class="quick" href="{{ url_for('conflicts_page') }}"><i>⚡</i><b>Conflict checker</b><span>Test a slot before booking</span></a>
<a class="quick" href="{{ url_for('book') }}"><i>📅</i><b>Smart booking</b><span>Reserve a free time slot</span></a>
<a class="quick" href="{{ url_for('weather_page') }}"><i>☀️</i><b>Weather</b><span>Field-work advice</span></a>
<a class="quick" href="{{ url_for('assistant_page') }}"><i>🎙️</i><b>Voice assistant</b><span>Ask in your own words</span></a></div></section></div>
<section class="panel"><div class="panel-head"><h2>🧭 How it works for farmers</h2></div><div class="quick-grid how-grid">
<a class="quick" href="{{ url_for('find_equipment') }}"><i>1️⃣</i><b>Find equipment</b><span>Search tractors, harvesters, sprayers and more with rates and owner contact.</span></a>
<a class="quick" href="{{ url_for('fg_shops') }}"><i>2️⃣</i><b>Locate nearby shops</b><span>Filter by machine and village, or use GPS for distance and directions.</span></a>
<a class="quick" href="{{ url_for('conflicts_page') }}"><i>3️⃣</i><b>Check conflicts</b><span>See clashes, free slots and alternative machines before you reserve.</span></a>
<a class="quick" href="{{ url_for('bookings') }}"><i>4️⃣</i><b>Book and track</b><span>Confirm your slot, call the provider and manage My Bookings.</span></a></div></section>
"""

OWNER_DASH = """
<section class="hero"><div class="hero-copy"><div class="eyebrow">🚜 EQUIPMENT OWNER WORKSPACE</div>
<h2>Welcome, {{ name }}.<br>Put every machine to work.</h2>
<p>Publish your equipment, keep your shop visible to farmers, and manage incoming bookings in one place.</p>
<a class="btn lime" href="{{ url_for('owner_equipment') }}">＋ Add equipment listing</a></div>
<div class="hero-stat"><strong>{{ upcoming }}</strong><span>upcoming bookings</span></div></section>
<section class="stats">
<div class="stat"><div class="stat-top">My listings <span class="stat-icon">🚜</span></div><strong>{{ listings }}</strong><small>Machines you published</small></div>
<div class="stat"><div class="stat-top">Available now <span class="stat-icon">✓</span></div><strong>{{ avail }}</strong><small>Visible to farmers</small></div>
<div class="stat"><div class="stat-top">Upcoming bookings <span class="stat-icon">◷</span></div><strong>{{ upcoming }}</strong><small>On your machines</small></div>
<div class="stat"><div class="stat-top">Shop profile <span class="stat-icon">🏬</span></div><strong style="font-size:22px;margin-top:20px">{{ 'Live' if shop else 'Not set up' }}</strong><small>{{ shop.shop_name if shop else 'Farmers cannot find your shop yet' }}</small></div></section>
<div class="grid2"><section class="panel"><div class="panel-head"><h2>Incoming bookings</h2><a class="muted" href="{{ url_for('owner_bookings') }}">Manage all →</a></div>
{% if incoming %}<div class="table-wrap"><table><thead><tr><th>Farmer</th><th>Machine</th><th>Date &amp; time</th><th>Priority</th></tr></thead><tbody>
{% for b in incoming %}<tr><td><b>{{ b.farmer }}</b><br><a class="muted" href="tel:{{ b.fphone }}">📞 {{ b.fphone }}</a></td><td>{{ b.icon }} {{ b.equipment }}</td><td>{{ b.booking_date }}<br><span class="muted">{{ b.start_time }}–{{ b.end_time }}</span></td><td><span class="pill {{ 'urgent' if b.priority=='Urgent' else '' }}">{{ b.priority }}</span></td></tr>{% endfor %}
</tbody></table></div>{% else %}<div class="empty">No bookings yet. Publish machines so farmers can reserve them.</div>{% endif %}</section>
<section class="panel"><div class="panel-head"><h2>Setup checklist</h2><span class="muted">{{ done }} of 3 done</span></div>
<div class="barline"><span style="width:{{ done/3*100 }}%"></span></div>
{% for label,ok,link in checklist %}<a class="quick" style="display:block;margin-bottom:10px" href="{{ link }}"><b>{{ '✅' if ok else '⬜' }} {{ label }}</b></a>{% endfor %}
<div class="tip">Farmers find you through Nearby Shops (needs a shop profile with GPS) and Find Equipment (needs listings).</div></section></div>
<section class="panel"><div class="panel-head"><h2>Owner tools</h2></div><div class="quick-grid how-grid">
<a class="quick" href="{{ url_for('owner_equipment') }}"><i>🚜</i><b>My listings</b><span>Add, pause or remove machines</span></a>
<a class="quick" href="{{ url_for('owner_shop') }}"><i>🏬</i><b>Shop profile</b><span>Address, equipment types, GPS</span></a>
<a class="quick" href="{{ url_for('owner_bookings') }}"><i>📋</i><b>Booking requests</b><span>Start, complete or cancel bookings</span></a>
<a class="quick" href="{{ url_for('maintenance') }}"><i>🔧</i><b>Maintenance</b><span>{{ maint }} pending reminder{{ '' if maint==1 else 's' }}</span></a>
<a class="quick" href="{{ url_for('conflicts_page') }}"><i>⚡</i><b>Conflict checker</b><span>Check clashes on your machines</span></a>
<a class="quick" href="{{ url_for('analytics') }}"><i>📊</i><b>Insights</b><span>Which machines farmers want</span></a>
<a class="quick" href="{{ url_for('weather_page') }}"><i>☀️</i><b>Weather</b><span>Plan servicing and pickups</span></a></div></section>
"""

OWNER_BOOKINGS = """
<div class="page-head"><div><h1>Booking Requests</h1><p class="sub">Every booking made on your machines. Contact the farmer, start the job, mark it complete or cancel.</p></div><a class="btn light" href="{{ url_for('conflicts_page') }}">⚡ Conflict checker</a></div>
<section class="panel"><div class="table-wrap"><table><thead><tr><th>Ref</th><th>Farmer</th><th>Machine</th><th>Schedule</th><th>Priority</th><th>Status</th><th>Action</th></tr></thead><tbody>
{% for b in rows %}<tr><td>#FG{{ '%04d'|format(b.id) }}</td><td><b>{{ b.farmer }}</b><br><a class="muted" href="tel:{{ b.fphone }}">📞 {{ b.fphone }}</a></td><td>{{ b.icon }} {{ b.equipment }}</td><td>{{ b.booking_date }}<br><span class="muted">{{ b.start_time }}–{{ b.end_time }}</span></td><td><span class="pill {{ 'urgent' if b.priority=='Urgent' else '' }}">{{ b.priority }}</span></td><td><span class="pill {{ 'cancel' if b.status=='Cancelled' else 'pending' if b.status=='Waiting' else '' }}">{{ b.status }}</span></td>
<td>{% if b.status in ('Confirmed','In Progress') %}<div class="actions" style="margin:0">{% if b.status=='Confirmed' %}<form method="post" action="{{ url_for('owner_booking_action', bid=b.id, action='start') }}"><button class="btn light">Start</button></form>{% endif %}<form method="post" action="{{ url_for('owner_booking_action', bid=b.id, action='complete') }}"><button class="btn">Complete</button></form><form method="post" action="{{ url_for('owner_booking_action', bid=b.id, action='cancel') }}" onsubmit="return confirm('Cancel this booking?')"><button class="btn danger">Cancel</button></form></div>{% else %}—{% endif %}</td></tr>{% endfor %}
</tbody></table>{% if not rows %}<div class="empty">No bookings on your machines yet.</div>{% endif %}</div></section>
"""

_NEXT = {"start": ("In Progress", ("Confirmed",)), "complete": ("Completed", ("Confirmed", "In Progress")),
         "cancel": ("Cancelled", ("Confirmed", "In Progress"))}


def setup(app, db, query_one, query_all, page):
    global _db, _q1, _qa, _page, dashboard_view
    _db, _q1, _qa, _page = db, query_one, query_all, page

    def dashboard():
        today = date.today().isoformat()
        uid = session["user_id"]
        if session.get("role") == "owner":
            with db() as con:
                listings, avail = con.execute("SELECT COUNT(*),COALESCE(SUM(status='Available'),0) FROM equipment WHERE owner_user_id=?", (uid,)).fetchone()
                upcoming = con.execute(f"""SELECT COUNT(*) FROM bookings b JOIN equipment e ON e.id=b.equipment_id
                    WHERE e.owner_user_id=? AND b.status IN {ACTIVE} AND b.booking_date>=?""", (uid, today)).fetchone()[0]
                shop = con.execute("SELECT shop_name FROM shops WHERE owner_user_id=?", (uid,)).fetchone()
                maint = con.execute("""SELECT COUNT(*) FROM maintenance m JOIN equipment e ON e.id=m.equipment_id
                    WHERE e.owner_user_id=? AND m.status='Pending'""", (uid,)).fetchone()[0]
                incoming = con.execute(f"""SELECT b.*,f.name farmer,f.phone fphone,e.name equipment,e.icon FROM bookings b
                    JOIN equipment e ON e.id=b.equipment_id JOIN farmers f ON f.id=b.farmer_id
                    WHERE e.owner_user_id=? AND b.status IN {ACTIVE} AND b.booking_date>=?
                    ORDER BY b.booking_date,b.start_time LIMIT 6""", (uid, today)).fetchall()
            checklist = [("Register your shop profile", bool(shop), url_for("owner_shop")),
                         ("Publish at least one machine", listings > 0, url_for("owner_equipment")),
                         ("Schedule a maintenance reminder", maint > 0, url_for("maintenance"))]
            return page("Owner Dashboard", "dashboard", OWNER_DASH, name=session.get("name", ""), listings=listings, avail=avail,
                        upcoming=upcoming, shop=shop, maint=maint, incoming=incoming, checklist=checklist,
                        done=sum(1 for c in checklist if c[1]))
        me = current_farmer()
        fid = me["id"] if me else -1
        with db() as con:
            mine = con.execute(f"SELECT COUNT(*) FROM bookings WHERE farmer_id=? AND status IN {ACTIVE} AND booking_date>=?", (fid, today)).fetchone()[0]
            nxt = con.execute(f"""SELECT booking_date,start_time FROM bookings WHERE farmer_id=? AND status IN {ACTIVE} AND booking_date>=?
                ORDER BY booking_date,start_time LIMIT 1""", (fid, today)).fetchone()
            avail = con.execute("SELECT COUNT(*) FROM equipment WHERE status='Available'").fetchone()[0]
            shops = con.execute("SELECT COUNT(*) FROM shops").fetchone()[0]
            recent = con.execute(f"""SELECT b.*,e.name equipment,e.icon,e.phone FROM bookings b JOIN equipment e ON e.id=b.equipment_id
                WHERE b.farmer_id=? AND b.status IN {ACTIVE} AND b.booking_date>=? ORDER BY b.booking_date,b.start_time LIMIT 6""", (fid, today)).fetchall()
        return page("Farmer Dashboard", "dashboard", FARMER_DASH, name=session.get("name", ""), mine=mine, nxt=nxt,
                    avail=avail, shops=shops, recent=recent)

    dashboard_view = dashboard

    @app.route("/owner/bookings")
    def owner_bookings():
        rows = query_all("""SELECT b.*,f.name farmer,f.phone fphone,e.name equipment,e.icon FROM bookings b
            JOIN equipment e ON e.id=b.equipment_id JOIN farmers f ON f.id=b.farmer_id
            WHERE e.owner_user_id=? ORDER BY b.booking_date DESC,b.start_time""", (session["user_id"],))
        return page("Booking Requests", "owner_bookings", OWNER_BOOKINGS, rows=rows)

    @app.post("/owner/bookings/<int:bid>/<action>")
    def owner_booking_action(bid, action):
        if action not in _NEXT:
            return redirect(url_for("owner_bookings"))
        new, allowed = _NEXT[action]
        row = query_one("""SELECT b.status FROM bookings b JOIN equipment e ON e.id=b.equipment_id
                           WHERE b.id=? AND e.owner_user_id=?""", (bid, session["user_id"]))
        if not row or row["status"] not in allowed:
            flash("That booking cannot be changed.", "error")
        else:
            with db() as con:
                con.execute("UPDATE bookings SET status=? WHERE id=?", (new, bid))
            flash(f"Booking marked {new.lower()}.")
        return redirect(url_for("owner_bookings"))
