from datetime import datetime
from urllib.parse import quote_plus

from flask import Flask, jsonify, render_template_string, request, url_for

app = Flask(__name__)
lab_data = {}

KNOWN = {
    "youtube": ("YouTube", "YT", "YouTube was detected in a browser tab."),
    "chatgpt": ("ChatGPT", "AI", "ChatGPT was detected in a browser tab."),
}

BASE = """
<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="5"><title>{{ title }}</title><script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
body{margin:0;font-family:Segoe UI,Arial;background:#f6f7fb;color:#1f2937}a{text-decoration:none;color:inherit}
.wrap{display:grid;grid-template-columns:240px 1fr;min-height:100vh}.side{background:#fffdf5;border-right:1px solid #eceff5;padding:18px;display:flex;flex-direction:column;gap:18px}
.brand{background:linear-gradient(#fde047,#facc15);border-radius:22px;padding:16px;text-align:center;box-shadow:0 12px 32px rgba(0,0,0,.08)}
.logo{width:96px;height:96px;object-fit:contain;display:block;margin:0 auto 10px}.nav a{display:flex;gap:10px;padding:12px;border-radius:14px;font-weight:700;color:#5b6078}.nav a.on{background:#f3e8ff;color:#6d28d9}
.main{padding:20px}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}.hero{display:grid;grid-template-columns:1.3fr 240px;gap:16px;margin-bottom:18px}
.card,.panel{background:#fff;border:1px solid #eceff5;border-radius:22px;box-shadow:0 12px 32px rgba(0,0,0,.06)}.heroCard{display:flex;gap:14px;align-items:center;padding:18px;background:linear-gradient(135deg,#fff9da,#fff3c4)}
.heroLogo{width:72px;height:72px;object-fit:contain}.dt{padding:18px}.actions,.badges{display:flex;gap:8px;flex-wrap:wrap}.btn,.badge{padding:8px 12px;border-radius:999px;font-size:12px;font-weight:700}
.btn{background:#fff;border:1px solid #e5e7eb}.btn.p{background:#f3e8ff;color:#6d28d9}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:18px}
.stat{padding:18px}.n{font-size:32px;font-weight:800}.m{color:#6b7280;font-size:12px}.grid{display:grid;grid-template-columns:1.2fr .8fr;gap:16px;margin-bottom:18px}
.panel{padding:18px}.head{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}.list{display:grid;gap:12px}
.row{display:grid;grid-template-columns:1fr auto;gap:10px;padding:14px;border:1px solid #eceff5;border-radius:18px;background:#fff}.arow{display:grid;grid-template-columns:52px 1fr auto auto;gap:10px;padding:14px;border:1px solid #eceff5;border-radius:18px;background:#fff}
.icon{width:52px;height:52px;border-radius:16px;background:#fee2e2;color:#dc2626;display:grid;place-items:center;font-weight:800}.t{font-weight:800}.sub{font-size:12px;color:#6b7280;line-height:1.5}
.alert{background:#fee2e2;color:#dc2626}.ok{background:#dcfce7;color:#16a34a}.info{background:#dbeafe;color:#2563eb}.detail{display:grid;grid-template-columns:1.2fr .8fr;gap:16px}
.box{padding:14px;border:1px solid #eceff5;border-radius:18px;background:#fff}
@media(max-width:1000px){.wrap,.hero,.grid,.detail{grid-template-columns:1fr}}@media(max-width:700px){.stats{grid-template-columns:1fr}.arow{grid-template-columns:52px 1fr}}
</style></head><body>
<div class="wrap"><aside class="side"><div class="brand"><img class="logo" src="{{ logo }}"><div><b>SIR C.R. REDDY COLLEGE, ELURU</b></div><div class="m">Lab Monitoring System</div></div>
<div class="nav">
<a class="{{ 'on' if page=='dashboard' else '' }}" href="{{ url_for('dashboard') }}">Dashboard</a>
<a class="{{ 'on' if page=='systems' else '' }}" href="{{ url_for('systems_page') }}">Systems</a>
<a class="{{ 'on' if page=='alerts' else '' }}" href="{{ url_for('alerts_page') }}">Alerts</a>
</div>
<div class="panel"><b>Live Tracking</b><div class="m" style="margin-top:6px">Supports YouTube and ChatGPT alerts together on the same system.</div></div></aside>
<main class="main"><div class="top"><h2 style="margin:0">{{ heading }}</h2><div class="badge info">Admin</div></div>{{ body|safe }}</main></div></body></html>
"""


def now():
    return datetime.now()


def ftime(dt):
    return dt.strftime("%I:%M %p")


def fdate(dt):
    return dt.strftime("%d %b %Y")


def norm_alert(name):
    raw = str(name).strip()
    item = KNOWN.get(raw.lower())
    if item:
        return {"name": item[0], "icon": item[1], "desc": item[2]}
    return {"name": raw, "icon": "AL", "desc": f"{raw} was detected in browser activity."}


def parse_alerts(data):
    names = []
    if isinstance(data.get("alerts"), list):
        names.extend(data["alerts"])
    if isinstance(data.get("detected_apps"), list):
        names.extend(data["detected_apps"])
    if isinstance(data.get("alert"), str) and data["alert"].strip():
        names.extend([x.strip() for x in data["alert"].split(",") if x.strip()])
    if isinstance(data.get("app_status"), dict):
        for k, v in data["app_status"].items():
            if v:
                names.append(k)
    seen, out = set(), []
    for name in names:
        info = norm_alert(name)
        key = info["name"].lower()
        if key not in seen:
            out.append(info)
            seen.add(key)
    return out


def update_system(system_name, alerts):
    ts = now()
    system = lab_data.get(system_name, {"name": system_name, "alerts": [], "history": []})
    system["last_time"] = ftime(ts)
    system["last_date"] = fdate(ts)
    system["alerts"] = [
        {"name": a["name"], "icon": a["icon"], "desc": a["desc"], "time": ftime(ts), "date": fdate(ts)}
        for a in alerts
    ]
    msg = "No restricted activity detected." if not system["alerts"] else "Detected: " + ", ".join(a["name"] for a in system["alerts"])
    system["history"].insert(0, {"msg": msg, "time": ftime(ts), "date": fdate(ts)})
    system["history"] = system["history"][:8]
    lab_data[system_name] = system
    return system


def stats():
    systems = list(lab_data.values())
    total = len(systems)
    online = sum(1 for s in systems if not s["alerts"])
    return {"total": total, "online": online, "alert_systems": total - online, "alerts": sum(len(s["alerts"]) for s in systems)}


def alert_rows():
    rows = []
    for s in lab_data.values():
        for a in s["alerts"]:
            rows.append({"system": s["name"], "system_key": quote_plus(s["name"]), **a})
    return list(reversed(rows))


def page(title, heading, body, current):
    return render_template_string(BASE, title=title, heading=heading, body=body, page=current, logo=url_for("static", filename="college-logo.png"))


@app.template_filter("urlencode")
def urlencode_filter(value):
    return quote_plus(str(value))


@app.route("/data", methods=["POST"])
def receive():
    data = request.get_json(silent=True) or {}
    name = str(data.get("system", "Unknown System")).strip() or "Unknown System"
    system = update_system(name, parse_alerts(data))
    return jsonify({"status": "ok", "system": system["name"], "alerts": [a["name"] for a in system["alerts"]], "online": not bool(system["alerts"])})


@app.route("/")
def dashboard():
    s = stats()
    rows = alert_rows()
    body = render_template_string(
        """
        <div class="hero">
            <div class="heroCard card"><img class="heroLogo" src="{{ logo }}"><div><div class="t" style="font-size:20px">Welcome, Admin</div><div class="sub">Cards, systems, and alerts are clickable. Both YouTube and ChatGPT can appear together for one system.</div></div></div>
            <div class="dt card"><div class="m">Last Updated</div><div class="t" style="font-size:18px">{{ d }}</div><div class="sub">{{ t }}</div></div>
        </div>
        <div class="actions">
            <a class="btn p" href="{{ url_for('load_demo') }}">Load Demo Data</a>
            <a class="btn" href="{{ url_for('clear_data') }}">Clear Data</a>
        </div>
        <div class="stats">
            <a class="stat card" href="{{ url_for('systems_page') }}"><div class="n">{{ s.total }}</div><div class="t">Total Systems</div><div class="m">All monitored systems</div></a>
            <a class="stat card" href="{{ url_for('systems_page', filter='online') }}"><div class="n">{{ s.online }}</div><div class="t">Online Systems</div><div class="m">Click to view online systems</div></a>
            <a class="stat card" href="{{ url_for('alerts_page') }}"><div class="n">{{ s.alerts }}</div><div class="t">Active Alerts</div><div class="m">Click to open the alert feed</div></a>
        </div>
        <div class="grid">
            <div class="panel"><div class="head"><b>Active Alerts</b><a href="{{ url_for('alerts_page') }}">View All</a></div><div class="list">
            {% if rows %}
                {% for r in rows[:5] %}
                    <a class="arow" href="{{ url_for('details_page') }}?system={{ r.system_key }}&alert={{ r.name|urlencode }}"><div class="icon">{{ r.icon }}</div><div><div class="t">{{ r.name }} Detected</div><div class="sub">System: {{ r.system }} | {{ r.desc }}</div></div><div class="m">{{ r.time }}</div><div class="badge alert">HIGH</div></a>
                {% endfor %}
            {% else %}
                <div class="box"><div class="t">No active alerts</div><div class="sub">Send data to /data and alerts will appear here.</div></div>
            {% endif %}
            </div></div>
            <div class="panel"><div class="head"><b>System Status</b></div><canvas id="c"></canvas></div>
        </div>
        <div class="panel"><div class="head"><b>Systems</b><a href="{{ url_for('systems_page') }}">View Full List</a></div><div class="list">
        {% for sys in systems %}
            <a class="row" href="{{ url_for('details_page') }}?system={{ sys.name|urlencode }}"><div><div class="t">{{ sys.name }}</div><div class="sub">Last update: {{ sys.last_time }} on {{ sys.last_date }}</div><div class="badges">{% if sys.alerts %}{% for a in sys.alerts %}<span class="badge alert">{{ a.name }}</span>{% endfor %}{% else %}<span class="badge ok">No active alerts</span>{% endif %}</div></div><div class="badge {{ 'alert' if sys.alerts else 'ok' }}">{{ 'Alert' if sys.alerts else 'Online' }}</div></a>
        {% else %}
            <div class="box"><div class="t">No systems yet</div><div class="sub">Use Load Demo Data or post data to /data.</div></div>
        {% endfor %}
        </div></div>
        <script>new Chart(document.getElementById('c'),{type:'doughnut',data:{labels:['Online','Alert Systems'],datasets:[{data:[{{ s.online }},{{ s.alert_systems }}],backgroundColor:['#22c55e','#ef4444'],borderWidth:0}]},options:{plugins:{legend:{display:true}},cutout:'70%'}})</script>
        """,
        s=type("S", (), s),
        rows=rows,
        systems=list(lab_data.values()),
        d=fdate(now()),
        t=ftime(now()),
        logo=url_for("static", filename="college-logo.png"),
    )
    return page("Dashboard", "Dashboard", body, "dashboard")


@app.route("/systems")
def systems_page():
    filt = request.args.get("filter", "all")
    systems = list(lab_data.values())
    if filt == "online":
        systems = [s for s in systems if not s["alerts"]]
    if filt == "alerts":
        systems = [s for s in systems if s["alerts"]]
    body = render_template_string(
        """
        <div class="actions">
            <a class="btn {{ 'p' if filt=='all' else '' }}" href="{{ url_for('systems_page') }}">All</a>
            <a class="btn {{ 'p' if filt=='online' else '' }}" href="{{ url_for('systems_page', filter='online') }}">Online</a>
            <a class="btn {{ 'p' if filt=='alerts' else '' }}" href="{{ url_for('systems_page', filter='alerts') }}">With Alerts</a>
        </div>
        <div class="panel"><div class="head"><b>Systems</b><span class="m">Click any system to open the detail page.</span></div><div class="list">
        {% for sys in systems %}
            <a class="row" href="{{ url_for('details_page') }}?system={{ sys.name|urlencode }}"><div><div class="t">{{ sys.name }}</div><div class="sub">Last update: {{ sys.last_time }} on {{ sys.last_date }}</div><div class="badges">{% if sys.alerts %}{% for a in sys.alerts %}<span class="badge alert">{{ a.name }}</span>{% endfor %}{% else %}<span class="badge ok">No active alerts</span>{% endif %}</div></div><div class="badge {{ 'alert' if sys.alerts else 'ok' }}">{{ 'Alert' if sys.alerts else 'Online' }}</div></a>
        {% else %}
            <div class="box"><div class="t">No systems in this view</div></div>
        {% endfor %}
        </div></div>
        """,
        systems=systems,
        filt=filt,
    )
    return page("Systems", "Systems", body, "systems")


@app.route("/alerts")
def alerts_page():
    rows = alert_rows()
    body = render_template_string(
        """
        <div class="panel"><div class="head"><b>Alerts Feed</b><span class="m">Click any alert to open the same detail page used by the systems list.</span></div><div class="list">
        {% for r in rows %}
            <a class="arow" href="{{ url_for('details_page') }}?system={{ r.system_key }}&alert={{ r.name|urlencode }}"><div class="icon">{{ r.icon }}</div><div><div class="t">{{ r.name }} Detected</div><div class="sub">System: {{ r.system }} | {{ r.desc }}</div></div><div class="m">{{ r.time }}</div><div class="badge alert">HIGH</div></a>
        {% else %}
            <div class="box"><div class="t">No alerts yet</div><div class="sub">When YouTube or ChatGPT is detected, alerts will appear here.</div></div>
        {% endfor %}
        </div></div>
        """,
        rows=rows,
    )
    return page("Alerts", "Alerts", body, "alerts")


@app.route("/details")
def details_page():
    system_name = request.args.get("system", "").strip()
    focus = request.args.get("alert", "").strip().lower()
    sys = lab_data.get(system_name)
    if not sys:
        return page("Not Found", "System Detail", '<div class="panel"><div class="box"><div class="t">System not found</div></div></div>', "systems")
    focused = None
    for a in sys["alerts"]:
        if a["name"].lower() == focus:
            focused = a
            break
    body = render_template_string(
        """
        <div class="detail">
            <div class="list">
                <div class="heroCard card"><img class="heroLogo" src="{{ logo }}"><div><div class="t" style="font-size:24px">{{ sys.name }}</div><div class="sub">Detailed page for current status, active alerts, and recent monitoring history.</div><div class="badges"><span class="badge {{ 'alert' if sys.alerts else 'ok' }}">{{ 'Alert Active' if sys.alerts else 'Online' }}</span><span class="badge info">Last update {{ sys.last_time }}</span></div></div></div>
                <div class="panel"><div class="head"><b>Current Alerts</b></div><div class="list">
                {% for a in sys.alerts %}
                    <div class="box"><div class="t">{{ a.name }}</div><div class="sub">{{ a.desc }}</div><div class="badges"><span class="badge alert">HIGH</span><span class="badge info">{{ a.time }}</span></div></div>
                {% else %}
                    <div class="box"><div class="t">No active alerts</div><div class="sub">This system is currently online.</div></div>
                {% endfor %}
                </div></div>
                <div class="panel"><div class="head"><b>Recent Monitoring History</b></div><div class="list">{% for h in sys.history %}<div class="box"><div class="t">{{ h.msg }}</div><div class="sub">{{ h.time }} on {{ h.date }}</div></div>{% endfor %}</div></div>
            </div>
            <div class="list">
                <div class="panel"><div class="head"><b>Focused View</b></div>{% if focused %}<div class="box"><div class="t">{{ focused.name }}</div><div class="sub">{{ focused.desc }}</div><div class="badges"><span class="badge alert">HIGH</span><span class="badge info">{{ focused.time }}</span></div></div>{% else %}<div class="box"><div class="t">System Summary</div><div class="sub">If you click a specific alert from the alerts page, it is highlighted here.</div></div>{% endif %}</div>
                <div class="panel"><div class="head"><b>Quick Navigation</b></div><div class="list"><a class="box" href="{{ url_for('systems_page') }}"><div class="t">Back to Systems</div></a><a class="box" href="{{ url_for('alerts_page') }}"><div class="t">Back to Alerts</div></a><a class="box" href="{{ url_for('dashboard') }}"><div class="t">Back to Dashboard</div></a></div></div>
            </div>
        </div>
        """,
        sys=sys,
        focused=focused,
        logo=url_for("static", filename="college-logo.png"),
    )
    return page("System Detail", "System Detail", body, "systems")


@app.route("/demo/load")
def load_demo():
    for payload in [
        {"system": "Lab-PC-07", "alerts": ["YouTube"]},
        {"system": "Lab-PC-12", "alerts": ["ChatGPT"]},
        {"system": "Lab-PC-18", "alerts": ["YouTube", "ChatGPT"]},
        {"system": "Lab-PC-21", "alerts": []},
    ]:
        update_system(payload["system"], parse_alerts(payload))
    return dashboard()


@app.route("/clear")
def clear_data():
    lab_data.clear()
    return dashboard()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
