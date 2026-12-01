"""CloudAI features (weather, GPS, voice assistant, workload lab, cost) added to FarmGrid."""
import re, time, statistics
from datetime import datetime
import requests
from flask import request, jsonify
from ml_engine import predict_weather_demo, run_demo_ml_workload
from cost_engine import estimate_lambda_cost

JS = '<script src="/static/cloud.js"></script>'
LEAF = ('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">'
        '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>')

WEATHER = """
<div class="page-head"><div><h1>Weather Intelligence</h1><p class="sub">Live forecast for your farm location, with a simple plan for field work.</p></div>
<div class="actions" style="margin:0"><button class="btn lime" onclick="useGPS()">⌖ Use my GPS</button><button class="btn light" onclick="loadWeather(12.2958,76.6394)">Load demo location</button></div></div>
<div class="grid2"><section class="panel"><div class="panel-head"><h2>Current weather</h2><span class="muted" id="weatherPlace">Mysuru demo coordinates</span></div>
<div class="wtemp" id="temperature">--°</div><div class="sub" id="weatherSummary">Loading weather...</div><p class="muted" id="gpsStatus"></p>
<div class="mgrid"><div class="mbox"><small>Humidity</small><b id="humidity">—</b></div><div class="mbox"><small>Wind</small><b id="wind">—</b></div><div class="mbox"><small>Rain chance</small><b id="rain">—</b></div></div></section>
<section class="panel"><div class="panel-head"><h2>Field work advice</h2><span class="muted">Rule-based</span></div><h3 id="predictionTitle">Waiting for forecast</h3>
<p class="sub" id="predictionAdvice">Forecast indicators will be interpreted here.</p><div class="tip" id="farmAdvice">Farm planning tip will appear with the forecast.</div><br>
<a class="btn" href="/book">＋ Book equipment</a><p class="muted" style="margin-top:14px">Simple educational rules, not an official warning or a trained forecasting model.</p></section></div>
<section class="panel"><div class="panel-head"><h2>Three-day outlook</h2><span class="muted">Open-Meteo</span></div><div class="days" id="forecastDays"><span class="muted">Forecast will appear here.</span></div></section>
""" + JS

ASSIST = """
<div class="page-head"><div><h1>Voice Assistant</h1><p class="sub">Ask by typing or speaking about equipment, bookings, weather, cost or cloud computing.</p></div></div>
<section class="form-card" style="max-width:none"><h2>Talk to FarmGrid</h2><p class="sub">Try: “which machines are available?”, “how does fair allocation work?” or “will it rain?”</p>
<div class="chat" id="chatOutput">Assistant: Hello! How can I help with your farm operations today?</div>
<div class="row"><input id="chatInput" placeholder="Type your question..."><button class="btn" onclick="sendChat()">Send</button></div>
<div class="row"><button class="btn light" onclick="startVoice()">🎤 Start speaking</button><button class="btn light" onclick="speakLast()">🔊 Read last answer</button></div>
<p class="muted" style="margin-top:14px">A small rule-based assistant that reads live FarmGrid data. Voice needs a supporting browser such as Chrome or Edge.</p></section>
""" + JS

LAB = """
<div class="page-head"><div><h1>AI Workload Lab</h1><p class="sub">Run a repeatable AI-style numerical workload and measure local execution time.</p></div><span class="pill">LOCAL SIMULATION</span></div>
<section class="stats"><div class="stat"><div class="stat-top">Tests this session <span class="stat-icon">⌁</span></div><strong id="testCount">0</strong><small>Workload runs</small></div>
<div class="stat"><div class="stat-top">Last avg. time <span class="stat-icon">◷</span></div><strong id="avgResponse">—</strong><small>Milliseconds per request</small></div>
<div class="stat"><div class="stat-top">Last cost estimate <span class="stat-icon">＄</span></div><strong id="lastCost">$0.000000</strong><small>Illustrative USD</small></div>
<div class="stat"><div class="stat-top">Status <span class="stat-icon">✓</span></div><strong>Online</strong><small>Local Flask server</small></div></section>
<div class="grid2"><section class="panel"><h2>Workload test</h2><p class="sub">Choose how many simulated requests to run (1–300).</p><br>
<div class="row" style="align-items:center"><input id="requestCount" type="range" min="1" max="300" value="20" oninput="requestValue.textContent=this.value"><b id="requestValue" style="font-size:22px">20</b></div>
<div class="actions"><button id="runBtn" class="btn lime" onclick="runWorkload()">▶ Run performance test</button></div>
<div class="mgrid"><div class="mbox"><small>Total time</small><b id="totalTime">—</b></div><div class="mbox"><small>Average / request</small><b id="avgTime">—</b></div><div class="mbox"><small>Min / max</small><b id="minMax">—</b></div><div class="mbox"><small>Est. Lambda cost</small><b id="costValue">—</b></div></div>
<div class="tip">This runs on your computer, not AWS Lambda. Measure real latency and billing after deployment.</div></section>
<section class="panel"><h2>Estimated cost of this test</h2><p class="sub">Every run shows an illustrative Lambda cost. Use the Cost Analysis page to try your own numbers.</p><br><a class="btn light" href="/cost">Open Cost Analysis</a><br><br><h2>Recent runs</h2><div class="table-wrap"><table><thead><tr><th>Time</th><th>Requests</th><th>Avg ms</th><th>Cost</th></tr></thead><tbody id="history"><tr><td colspan="4" class="muted">No runs yet.</td></tr></tbody></table></div></section></div>
""" + JS

GPS = LEAF + """
<div class="page-head"><div><h1>GPS Location</h1><p class="sub">Find your position on the map. Your browser asks permission first.</p></div>
<div class="actions" style="margin:0"><button class="btn lime" onclick="useGPS()">⌖ Use my GPS</button><a class="btn light" id="wxLink" href="/weather" style="display:none">☀ See weather here</a></div></div>
<section class="panel"><div id="map"></div><p class="muted" id="gpsStatus" style="margin-top:10px">The map starts at the Mysuru demo location. Choose “Use my GPS” to update it.</p></section>
""" + JS

COST = """
<div class="page-head"><div><h1>Cost Analysis</h1><p class="sub">Estimate serverless compute charges from requests, memory and run time.</p></div><span class="pill">ILLUSTRATIVE</span></div>
<div class="grid2"><section class="form-card" style="max-width:none"><h2>Your workload</h2><p class="sub" style="margin-bottom:18px">Enter values or reuse your last Workload Lab result.</p>
<div class="form-grid"><div class="field"><label>REQUESTS</label><input id="cReq" type="number" min="1" max="100000000" value="100000"></div>
<div class="field"><label>MEMORY</label><select id="cMem"><option>128</option><option>256</option><option selected>512</option><option>1024</option><option>2048</option></select></div>
<div class="field full"><label>AVERAGE DURATION (MILLISECONDS)</label><input id="cDur" type="number" min="0.001" step="any" value="200"></div></div>
<div class="actions"><button id="calcBtn" class="btn lime" onclick="calcCost()">Calculate cost</button><button class="btn light" onclick="useLast()">Use last workload result</button></div></section>
<section class="panel"><h2>Estimated cost</h2><div class="mgrid"><div class="mbox"><small>Request charges</small><b id="cReqCost">—</b></div><div class="mbox"><small>Compute charges</small><b id="cComp">—</b></div><div class="mbox"><small>Total (USD)</small><b id="cTotal">—</b></div><div class="mbox"><small>GB-seconds</small><b id="cGbs">—</b></div></div>
<div class="tip">Uses example Lambda rates: $0.20 per million requests and $0.0000166667 per GB-second. It excludes free tier, API Gateway, data transfer, logs, storage, taxes and regional price differences. Check current provider pricing before budgeting.</div></section></div>
<section class="panel"><div class="eq"><div class="mbox"><small>Request charges</small><b>Requests ÷ 1,000,000 × $0.20</b></div><div class="mbox"><small>Compute charges</small><b>GB memory × seconds × requests × rate</b></div><div class="mbox"><small>Estimated compute cost</small><b>Requests + compute</b></div></div></section>
""" + JS

ARCH = """
<div class="page-head"><div><h1>Architecture</h1><p class="sub">How the FarmGrid and Serverless AI features fit together.</p></div></div>
<section class="panel arch"><div class="panel-head"><h2>System architecture</h2></div>
<div class="abox">USER INTERFACE<small>FarmGrid dashboard · Voice · GPS map</small></div>↓
<div class="abox">PYTHON API LAYER<small>Flask routes</small></div>↓
<div class="agrid"><div class="abox">BOOKING + SQLITE</div><div class="abox">WEATHER SERVICE</div><div class="abox">CHAT SERVICE</div><div class="abox">ML WORKLOAD</div><div class="abox">COST ENGINE</div></div>↓
<div class="abox">SERVERLESS DEPLOYMENT<small>AWS Lambda · API Gateway · CloudWatch (deployment stage)</small></div></section>
"""

CSS = """
.wtemp{font:800 58px Manrope;letter-spacing:-2px;color:#d7ff91;margin:4px 0}
.mgrid,.days{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:16px 0}
.mbox,.day{background:#0b2418;border:1px solid #244735;border-radius:13px;padding:13px}
.mbox small,.day small{display:block;color:#9db4a6;font-size:10px;margin:3px 0}
.mbox b,.day b{display:block;font:800 16px Manrope;margin-top:5px}
#map{height:320px;border-radius:14px;z-index:1}
.chat{background:#091e14;border:1px solid #31543e;border-radius:13px;padding:14px;min-height:160px;max-height:340px;overflow:auto;font-size:12px;line-height:1.8;white-space:pre-wrap;margin-top:16px}
.row{display:flex;gap:9px;margin-top:12px;flex-wrap:wrap}.row input{flex:1;min-width:180px}
input[type=range]{padding:0;accent-color:#a8e66b}
.arch{text-align:center;color:#9db4a6}.abox{background:#183a29;border:1px solid #31583c;border-radius:12px;padding:12px;font-size:11px;font-weight:700;color:#eaffd6;max-width:520px;margin:6px auto}
.abox small{display:block;color:#9db4a6;font-weight:400;margin-top:4px}
.agrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:9px;margin:6px 0}.agrid .abox{max-width:none;margin:0}
.eq{display:flex;gap:10px;flex-wrap:wrap}.eq>div{flex:1;min-width:150px}
"""

def _link(key, href, ico, label):
    return f'<a class="{{{{ \'active\' if active==\'{key}\' else \'\' }}}}" href="{href}"><span class="ico">{ico}</span><span>{label}</span></a>'

NAV = ('<div class="nav-label">Serverless AI Cloud</div>'
       + _link("weather", "/weather", "☀", "Weather Intelligence")
       + _link("assistant", "/assistant", "🎙", "Voice Assistant")
       + _link("gps", "/gps", "⌖", "GPS Location")
       + _link("lab", "/lab", "⌁", "AI Workload Lab")
       + _link("cost", "/cost", "＄", "Cost Analysis")
       + _link("architecture", "/architecture", "▦", "Architecture"))


def farm_advice(rain, temp):
    if rain >= 70: return "Heavy rain likely: postpone spraying and harvesting, and book tillage or sowing equipment for after the rain."
    if rain >= 35: return "Rain is possible: keep sprayer jobs flexible and avoid long outdoor bookings."
    if temp >= 35: return "Hot day: schedule field work for early morning or evening."
    return "Good window for field work: a sensible time to reserve equipment."


def chat_reply(msg, query_one):
    m = msg.lower()
    words = set(re.findall(r"\w+", m))
    has = lambda *w: any(x in m for x in w)
    if has("weather", "rain", "temperature", "forecast"):
        return "Open Weather Intelligence to see current conditions, a 3-day forecast and field-work advice. I do not replace official weather warnings."
    if has("available", "equipment", "machine", "tractor"):
        n = query_one("SELECT COUNT(*) n FROM equipment WHERE status='Available'")["n"]
        return f"{n} machines are available right now. Open Equipment Hub to compare rates, or Smart Booking to reserve a slot."
    if has("booking", "book", "reserve", "schedule"):
        n = query_one("SELECT COUNT(*) n FROM bookings WHERE status='Confirmed'")["n"]
        return f"There are {n} confirmed bookings. Smart Booking rejects overlapping slots for the same machine automatically."
    if has("priority", "fair", "allocation"):
        return "Requests are ranked Urgent, then High, then Normal. A confirmed reservation is never overridden automatically."
    if has("cost", "price", "expensive", "billing"):
        return "Cost Analysis estimates serverless cost from request count, memory and duration. It is illustrative; verify current provider prices."
    if has("scale", "scaling", "load", "requests"):
        return "Use the AI Workload Lab to simulate 1–300 requests. It reports local execution time and an illustrative cost estimate."
    if has("serverless", "lambda", "cloud"):
        return "Serverless runs code on demand without you managing servers; the provider scales it and bills by usage."
    if words & {"hello", "hi", "hey"}:
        return "Hello! I can help with equipment, bookings, fair allocation, weather, workload testing and cost estimates."
    return "I can help with equipment, bookings, weather, serverless computing and cost estimates. Try asking about one of those."


def register(app, page, query_one):
    measurements = []

    @app.route("/weather")
    def weather_page(): return page("Weather & GPS", "weather", WEATHER)

    @app.route("/assistant")
    def assistant_page(): return page("Voice Assistant", "assistant", ASSIST)

    @app.route("/lab")
    def lab_page(): return page("AI Workload Lab", "lab", LAB)

    @app.route("/gps")
    def gps_page(): return page("GPS Location", "gps", GPS)

    @app.route("/cost")
    def cost_page(): return page("Cost Analysis", "cost", COST)

    @app.route("/architecture")
    def architecture_page(): return page("Architecture", "architecture", ARCH)

    @app.route("/api/cost", methods=["POST"])
    def api_cost():
        b = request.get_json(silent=True) or {}
        try:
            n = max(1, min(int(float(b.get("requests", 1))), 100_000_000))
            mem = max(128, min(int(float(b.get("memory_mb", 512))), 10240))
            dur = max(0.001, min(float(b.get("duration_ms", 200)), 900_000)) / 1000
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "Enter valid numbers."}), 400
        gb_s = (mem / 1024) * dur * n
        return jsonify({"ok": True, "request_cost": (n / 1_000_000) * 0.20, "compute_cost": gb_s * 0.0000166667,
                        "gb_seconds": gb_s, "total": estimate_lambda_cost(n, mem, dur)})

    @app.route("/api/weather")
    def api_weather():
        try:
            lat = float(request.args.get("lat", "12.2958")); lon = float(request.args.get("lon", "76.6394"))
            if not (-90 <= lat <= 90 and -180 <= lon <= 180): raise ValueError
        except ValueError:
            return jsonify({"ok": False, "error": "Invalid coordinates."}), 400
        try:
            r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=12, params={
                "latitude": lat, "longitude": lon, "forecast_days": 3, "timezone": "auto",
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,wind_speed_10m",
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max"})
            r.raise_for_status()
            data = r.json(); cur = data.get("current", {}); day = data.get("daily", {})
            rain = (day.get("precipitation_probability_max") or [0])[0] or 0
            temp = cur.get("temperature_2m", 25)
            return jsonify({"ok": True, "current": cur, "daily": day,
                "summary": f"Currently {temp}°C. Humidity is {cur.get('relative_humidity_2m', 'N/A')}%. Today's maximum rain probability is {rain}%.",
                "prediction": predict_weather_demo(temp, cur.get("relative_humidity_2m", 60), rain),
                "farm_advice": farm_advice(rain, temp or 25)})
        except Exception:
            return jsonify({"ok": False, "error": "Weather service is unavailable. Check internet access and try again."}), 502

    @app.route("/api/workload", methods=["POST"])
    def api_workload():
        try: count = max(1, min(int((request.get_json(silent=True) or {}).get("requests", 20)), 300))
        except (TypeError, ValueError): count = 20
        times = []; start = time.perf_counter()
        for i in range(count):
            t0 = time.perf_counter(); run_demo_ml_workload(seed=i); times.append((time.perf_counter() - t0) * 1000)
        avg = statistics.mean(times)
        rec = {"timestamp": datetime.now().strftime("%H:%M:%S"), "requests": count,
               "total_ms": round((time.perf_counter() - start) * 1000, 2), "avg_ms": round(avg, 3),
               "min_ms": round(min(times), 3), "max_ms": round(max(times), 3), "memory_mb": 512,
               "estimated_lambda_cost_usd": estimate_lambda_cost(count, 512, avg / 1000),
               "note": "Local simulation. Timings are not AWS Lambda measurements."}
        measurements.append(rec)
        return jsonify({"ok": True, "result": rec, "history": measurements[-10:]})

    @app.route("/api/metrics")
    def api_metrics(): return jsonify({"history": measurements[-10:]})

    @app.route("/api/chat", methods=["POST"])
    def api_chat():
        msg = ((request.get_json(silent=True) or {}).get("message") or "").strip()
        return jsonify({"reply": chat_reply(msg, query_one) if msg else "Please ask me a question."})

    @app.route("/api/health")
    def api_health(): return jsonify({"status": "online", "service": "FarmGrid + CloudAI"})
