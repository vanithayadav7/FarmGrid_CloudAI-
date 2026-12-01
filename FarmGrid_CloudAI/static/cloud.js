const $ = id => document.getElementById(id);
const setText = (id, t) => { const e = $(id); if (e) e.textContent = t; };
let map, marker, lastReply = "";

document.addEventListener("DOMContentLoaded", () => {
  if ($("map") && window.L) {
    map = L.map("map").setView([12.2958, 76.6394], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {attribution: "&copy; OpenStreetMap contributors"}).addTo(map);
    marker = L.marker([12.2958, 76.6394]).addTo(map).bindPopup("Demo location: Mysuru");
  }
  if ($("temperature")) {
    const q = new URLSearchParams(location.search), la = parseFloat(q.get("lat")), lo = parseFloat(q.get("lon"));
    isNaN(la) || isNaN(lo) ? loadWeather(12.2958, 76.6394) : loadWeather(la, lo);
  }
  if ($("calcBtn")) calcCost();
  if ($("chatInput")) $("chatInput").addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });
});

async function loadWeather(lat, lon) {
  setText("weatherSummary", "Loading weather data...");
  try {
    const data = await (await fetch(`/api/weather?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`)).json();
    if (!data.ok) throw new Error(data.error);
    const c = data.current, d = data.daily;
    setText("temperature", `${Math.round(c.temperature_2m)}°C`);
    setText("humidity", `${c.relative_humidity_2m}%`);
    setText("wind", `${c.wind_speed_10m} km/h`);
    setText("rain", `${(d.precipitation_probability_max || [0])[0]}%`);
    setText("weatherSummary", data.summary);
    setText("predictionTitle", data.prediction.condition);
    setText("predictionAdvice", data.prediction.advice);
    setText("farmAdvice", data.farm_advice);
    setText("weatherPlace", `${Number(lat).toFixed(3)}, ${Number(lon).toFixed(3)}`);
    $("forecastDays").innerHTML = d.time.map((t, i) => `<div class="day"><small>${new Date(t + "T12:00:00").toLocaleDateString(undefined, {weekday: "short", month: "short", day: "numeric"})}</small><b>${Math.round(d.temperature_2m_max[i])}° / ${Math.round(d.temperature_2m_min[i])}°</b><small>Rain chance: ${d.precipitation_probability_max[i] ?? "—"}%</small></div>`).join("");
  } catch (err) { setText("weatherSummary", err.message || "Could not load weather."); }
}

function useGPS() {
  if (!navigator.geolocation) return setText("gpsStatus", "GPS is not supported by this browser.");
  setText("gpsStatus", "Waiting for your location permission...");
  navigator.geolocation.getCurrentPosition(p => {
    const lat = p.coords.latitude, lon = p.coords.longitude;
    if (map) { map.setView([lat, lon], 14); marker.setLatLng([lat, lon]).bindPopup("Your current location").openPopup(); }
    setText("gpsStatus", `Location detected: ${lat.toFixed(5)}, ${lon.toFixed(5)}. Weather updated.`);
    const wx = $("wxLink"); if (wx) { wx.href = `/weather?lat=${lat}&lon=${lon}`; wx.style.display = "inline-flex"; }
    if ($("temperature")) loadWeather(lat, lon);
  }, e => setText("gpsStatus", e.code === 1 ? "Location permission was denied. Allow it in browser settings or use the demo location." : "Unable to detect location. Try again or use the demo location."),
  {enableHighAccuracy: true, timeout: 12000, maximumAge: 60000});
}

async function runWorkload() {
  const btn = $("runBtn"); btn.disabled = true; btn.textContent = "Running test...";
  try {
    const data = await (await fetch("/api/workload", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({requests: Number($("requestCount").value)})})).json();
    if (!data.ok) throw new Error(data.error || "Test failed");
    const r = data.result;
    setText("totalTime", `${r.total_ms} ms`); setText("avgTime", `${r.avg_ms} ms`);
    setText("minMax", `${r.min_ms} / ${r.max_ms} ms`); setText("costValue", `$${r.estimated_lambda_cost_usd.toFixed(8)}`);
    try { localStorage.setItem("lastAvgMs", r.avg_ms); } catch (e) {}
    setText("testCount", Number($("testCount").textContent) + 1);
    setText("avgResponse", `${r.avg_ms} ms`); setText("lastCost", `$${r.estimated_lambda_cost_usd.toFixed(6)}`);
    $("history").innerHTML = data.history.slice().reverse().map(h => `<tr><td>${h.timestamp}</td><td>${h.requests}</td><td>${h.avg_ms}</td><td>$${h.estimated_lambda_cost_usd.toFixed(8)}</td></tr>`).join("");
  } catch (e) { alert(e.message); }
  finally { btn.disabled = false; btn.textContent = "▶ Run performance test"; }
}

async function sendChat() {
  const input = $("chatInput"), out = $("chatOutput"), message = input.value.trim();
  if (!message) return;
  out.textContent += `\nYou: ${message}`; input.value = "";
  try {
    const data = await (await fetch("/api/chat", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({message})})).json();
    lastReply = data.reply; out.textContent += `\nAssistant: ${data.reply}`;
  } catch (e) { out.textContent += "\nAssistant: Could not reach the server."; }
  out.scrollTop = out.scrollHeight;
}

function startVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return alert("Speech recognition is not supported in this browser. Try Chrome or Edge, or type your question.");
  const rec = new SR(); rec.lang = "en-IN"; rec.interimResults = false;
  rec.onresult = ev => { $("chatInput").value = ev.results[0][0].transcript; sendChat(); };
  rec.onerror = () => alert("Voice input could not be captured. Please try again or type your question.");
  rec.start();
}

function speakLast() {
  if (!lastReply) return alert("Ask a question first.");
  if (!("speechSynthesis" in window)) return alert("Speech output is not supported in this browser.");
  const u = new SpeechSynthesisUtterance(lastReply); u.lang = "en-IN"; speechSynthesis.speak(u);
}

async function calcCost() {
  const body = {requests: Number($("cReq").value), memory_mb: Number($("cMem").value), duration_ms: Number($("cDur").value)};
  try {
    const d = await (await fetch("/api/cost", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)})).json();
    if (!d.ok) throw new Error(d.error);
    setText("cReqCost", "$" + d.request_cost.toFixed(8)); setText("cComp", "$" + d.compute_cost.toFixed(8));
    setText("cTotal", "$" + d.total.toFixed(8)); setText("cGbs", d.gb_seconds.toFixed(2));
  } catch (e) { alert(e.message || "Could not calculate."); }
}

function useLast() {
  let v; try { v = localStorage.getItem("lastAvgMs"); } catch (e) {}
  if (!v) return alert("Run a test in the AI Workload Lab first.");
  $("cDur").value = v; calcCost();
}
