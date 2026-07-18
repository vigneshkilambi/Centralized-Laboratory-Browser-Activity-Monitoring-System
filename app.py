from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
from urllib.parse import quote_plus

from flask import Flask, jsonify, render_template_string, request, send_file, url_for

app = Flask(__name__)
lab_data = {}
alert_history = []
ONLINE_TIMEOUT_SECONDS = 20
ALERT_HISTORY_LIMIT = 100
DB_PATH = Path(app.root_path) / "lab_monitor.db"
SIDEBAR_CARD_IMAGE = Path(
    r"C:\Users\LENOVO\.cursor\projects\c-Users-LENOVO-OneDrive-Documents-New-project\assets\c__Users_LENOVO_AppData_Roaming_Cursor_User_workspaceStorage_6f7efc328e3c7d7e27f9a3169db016cf_images_3-ea2f82d8-f897-4600-a387-9f9436b5c125.png"
)

KNOWN = {
    "youtube": ("YouTube", "youtube", "YouTube was detected in a browser tab."),
    "chatgpt": ("ChatGPT", "chatgpt", "ChatGPT was detected in a browser tab."),
}

BASE = """
<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }}</title><script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{--gap:12px;--gap-sm:8px;--radius:14px;--radius-sm:10px;--sidebar-w:220px;--content-max:1280px;--shadow:0 6px 20px rgba(0,0,0,.06);--border:#eceff5;--text:#1f2937;--muted:#6b7280}
*{box-sizing:border-box}body{margin:0;font-family:Segoe UI,Arial,Helvetica,sans-serif;background:#f6f7fb;color:var(--text);line-height:1.4}a{text-decoration:none;color:inherit}
.overlay{display:none;position:fixed;inset:0;background:rgba(15,23,42,.35);z-index:90}.overlay.open{display:block}
.wrap{display:grid;grid-template-columns:var(--sidebar-w) 1fr;min-height:100vh}
.side{background:#fffdf8;border-right:1px solid var(--border);padding:9px 9px 10px;display:flex;flex-direction:column;gap:8px;position:sticky;top:0;height:100vh;overflow-y:auto;z-index:100;transition:transform .25s ease}
.brand{display:flex;align-items:center;gap:8px;padding:4px 2px}.brandText{display:flex;flex-direction:column;gap:2px}.brandMain{font-size:11px;font-weight:800;line-height:1.25;letter-spacing:.01em;color:#cc1f1f}.brandSub{font-size:9px;color:#8b90a2;font-weight:700}
.logo{width:44px;height:44px;object-fit:contain;display:block;border-radius:50%;flex:0 0 auto}
.nav{display:flex;flex-direction:column;gap:4px}.nav a{display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:var(--radius-sm);font-weight:700;color:#5b6078;font-size:13px;transition:background .15s,color .15s}.nav a.on{background:#f3edff;color:#6d28d9;box-shadow:inset 0 0 0 1px #ede3ff}.navCount{margin-left:auto;min-width:19px;padding:1px 6px;border-radius:999px;background:#fee2e2;color:#dc2626;font-size:9px;font-weight:800;text-align:center}.navCount.zero{display:none}
.menuIcon{width:20px;height:20px;display:grid;place-items:center;color:inherit;flex:0 0 20px}
.downloadBtn{display:flex;align-items:center;justify-content:center;gap:6px;padding:9px 10px;border-radius:var(--radius-sm);background:linear-gradient(135deg,#7c3aed,#5b21b6);color:#fff;font-weight:700;font-size:12px;box-shadow:var(--shadow)}
.sideInfo{margin-top:auto;min-height:0;padding-top:10px}.sideInfoCard{display:block;width:100%;max-height:310px;object-fit:contain;border-radius:var(--radius);box-shadow:0 6px 16px rgba(219,184,51,.22)}
.content-area{min-width:0;display:flex;flex-direction:column}
.top{display:flex;align-items:center;justify-content:space-between;gap:var(--gap-sm);padding:12px max(16px,calc((100% - var(--content-max))/2));background:#fff;border-bottom:1px solid var(--border);flex-wrap:wrap;position:sticky;top:0;z-index:50}
.menu-toggle{display:none;align-items:center;justify-content:center;width:36px;height:36px;border:1px solid var(--border);border-radius:var(--radius-sm);background:#fff;cursor:pointer;padding:0;flex:0 0 36px;color:#5b6078}
.searchWrap{flex:1;min-width:190px;max-width:440px}.searchBar{display:flex;align-items:center;gap:9px;background:#f9fafb;border:1px solid var(--border);border-radius:999px;padding:0 14px;height:38px;transition:border-color .15s,box-shadow .15s}.searchBar:focus-within{border-color:#c4b5fd;box-shadow:0 0 0 3px rgba(109,40,217,.1);background:#fff}
.searchMagnifier{display:grid;place-items:center;color:#9ca3af;flex:0 0 18px}.searchMagnifier svg{width:16px;height:16px;display:block}
.searchSystemIcon{display:grid;place-items:center;flex:0 0 22px;opacity:.85}.searchBar input{flex:1;min-width:0;border:none;outline:none;font-size:13px;font-family:inherit;background:transparent}
.headerActions,.dashboardActions{display:flex;align-items:center;gap:var(--gap-sm);flex-wrap:wrap}
.main{width:100%;max-width:var(--content-max);margin:0 auto;padding:14px 16px 18px;flex:1}
.card,.panel{background:#fff;border:1px solid var(--border);border-radius:var(--radius);box-shadow:var(--shadow)}
.welcome{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:11px 16px;margin-bottom:8px;background:linear-gradient(135deg,#fff9da,#fff3c4);min-height:78px}
.welcomeMain{display:flex;align-items:center;gap:11px;min-width:0}.welcomeLogo{width:50px;height:50px;object-fit:contain;flex:0 0 50px}.welcomeText{min-width:0}.welcomeText .t{font-size:16px;margin-bottom:2px}.welcomeText .sub{font-size:11px;line-height:1.35;margin:0}.welcomeUpdated{flex:0 0 auto;padding-left:16px;border-left:1px solid rgba(107,114,128,.2);text-align:right}.welcomeUpdated .m{font-size:9px;text-transform:uppercase;letter-spacing:.05em}.welcomeUpdated .t{font-size:13px}.dashboardActions{justify-content:flex-end;margin-bottom:var(--gap)}
.actions,.badges{display:flex;gap:var(--gap-sm);flex-wrap:wrap;align-items:center}
.btn,.badge{padding:5px 10px;border-radius:999px;font-size:11px;font-weight:700;line-height:1.3;display:inline-flex;align-items:center}
.btn{background:#fff;border:1px solid #e5e7eb;transition:background .15s,border-color .15s}.btn:hover{background:#f9fafb}.btn.p{background:#f3e8ff;color:#6d28d9;border-color:#e9d5ff}
.badge.alert.high{padding:1px 6px;font-size:9px;font-weight:800;letter-spacing:.04em;align-self:center}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:var(--gap);margin-bottom:var(--gap)}
.stat{padding:7px 10px;display:flex;flex-direction:column;justify-content:center;min-height:72px;transition:transform .15s,box-shadow .15s}.stat:hover{transform:translateY(-1px);box-shadow:0 8px 22px rgba(0,0,0,.08)}
.metric{display:flex;align-items:center;gap:8px;height:100%}.metric-icon,.statIcon{width:36px;height:36px;border-radius:11px;display:grid;place-items:center;flex:0 0 36px}.metric-icon .statIcon{background:transparent!important;width:100%;height:100%}
.metric-icon svg,.statIcon svg{width:22px;height:22px;display:block}
.n{font-size:22px;font-weight:800;letter-spacing:-.02em;line-height:1.05}.stat .t{font-size:11px;font-weight:800;margin-top:1px}.m{color:var(--muted);font-size:10px;font-weight:600;margin:0;line-height:1.25}
.grid{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(300px,.65fr);gap:var(--gap);margin-bottom:var(--gap)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:var(--gap);margin-bottom:var(--gap)}
.panel{padding:8px 10px}.head{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;gap:7px}.head b{font-size:13px}.head .m,.head a{font-size:11px}
.list{display:grid;gap:5px}
.row{display:grid;grid-template-columns:1fr auto;gap:7px;padding:7px 9px;border:1px solid var(--border);border-radius:var(--radius-sm);background:#fff;align-items:center}
.arow{display:grid;grid-template-columns:34px 1fr auto auto;gap:6px;padding:5px 8px;border:1px solid var(--border);border-radius:var(--radius-sm);background:#fff;align-items:center}
.icon{width:36px;height:36px;border-radius:10px;background:#fff;display:grid;place-items:center;border:1px solid #f1f3f8;flex:0 0 36px}.icon svg{width:22px;height:22px}
.t{font-weight:800;letter-spacing:-.01em;font-size:13px}.sub{font-size:11px;color:var(--muted);line-height:1.35;font-weight:600}.eyebrow{font-size:9px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.alert{background:#fee2e2;color:#dc2626}.ok{background:#dcfce7;color:#16a34a}.info{background:#dbeafe;color:#2563eb}.offline{background:#e5e7eb;color:#4b5563}
.detail{display:grid;grid-template-columns:1.2fr .8fr;gap:var(--gap)}.box{padding:10px;border:1px solid var(--border);border-radius:var(--radius-sm);background:#fff}
.statTop{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}
.statIcon svg,.icon svg,.appMark svg,.heroMini svg,.heroLogo{width:auto;height:auto}.appMark{display:inline-grid;place-items:center;flex:0 0 24px;width:24px;height:24px;border-radius:8px;background:#fff;border:1px solid #f1f3f8;vertical-align:middle}.appMark svg{width:16px;height:16px}
.titleLine{display:flex;align-items:center;gap:6px}.heroMini{display:grid;place-items:center;width:30px;height:30px;border-radius:8px;background:#fff;border:1px solid var(--border)}.heroMini svg{width:18px;height:18px}
.searchInfo{margin-bottom:var(--gap)}.heroCard{display:flex;gap:12px;align-items:center;padding:14px;background:linear-gradient(135deg,#fff9da,#fff3c4)}.heroLogo{width:56px;height:56px;object-fit:contain;flex:0 0 56px}
.legend{display:grid;gap:5px;margin-top:6px}.legendRow{display:flex;justify-content:space-between;gap:8px;font-size:11px;color:var(--muted);font-weight:700}.legendLeft{display:flex;align-items:center;gap:6px}
.dot{width:10px;height:10px;border-radius:50%;flex:0 0 10px}.yellow{background:#ffcc00}.purple{background:#6d28d9}.green{background:#22c55e}
.process{display:grid;grid-template-columns:24px 1fr auto 90px;gap:8px;align-items:center;padding:2px 0}.bar{height:6px;border-radius:999px;background:#f1f2f7;overflow:hidden}.fill{height:100%;border-radius:999px}
.chartBox{height:145px;position:relative}.chartBox canvas{max-height:100%!important}
.pieGrid{display:grid;grid-template-columns:1fr 1fr;gap:var(--gap)}.pieCard{padding:6px;display:flex;flex-direction:column;align-items:center}.pieCard canvas{max-width:120px!important;max-height:120px!important;margin:0 auto}
.pieCard .legend{width:100%;margin-top:4px}
.section-gap{margin-bottom:var(--gap)}.grid.section-gap,.grid2{align-items:start}.grid.section-gap>.panel{max-height:240px;display:flex;flex-direction:column}.grid.section-gap .chartBox,.grid.section-gap .liveAlertsPanel .list{flex:1;min-height:0}
.liveAlertsPanel .list{max-height:190px;overflow-y:auto;gap:4px}.liveAlertsPanel .arow{padding:4px 7px}
.emptyState{display:flex;align-items:center;gap:10px;padding:12px;border:1px dashed #dfe4ee;border-radius:var(--radius-sm);background:#fafbfe}.emptyIcon{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;flex:0 0 32px;background:#dcfce7;color:#16a34a;font-size:16px;font-weight:800}.emptyIcon.info{background:#f3e8ff;color:#6d28d9}.detailFacts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.fact{padding:8px;border:1px solid var(--border);border-radius:var(--radius-sm);background:#fafbfe}.fact .t{margin-top:2px}.duration{white-space:nowrap}.footer{padding:12px 16px 16px;text-align:center;color:var(--muted);font-size:10px;line-height:1.5}.footer b{color:#cc1f1f}
.fade-update{transition:opacity .25s ease}.fade-update.updating{opacity:.55}
@media(max-width:1000px){.grid,.grid2,.detail{grid-template-columns:1fr}.chartBox{height:140px}}
@media(max-width:768px){
.overlay.open{display:block}.menu-toggle{display:inline-flex}
.wrap{display:block}.side{position:fixed;left:0;top:0;bottom:0;width:min(260px,86vw);transform:translateX(-105%);box-shadow:8px 0 28px rgba(0,0,0,.12)}.side.open{transform:translateX(0)}
.brand{flex-direction:column;text-align:center;padding:8px 4px 6px;gap:4px}.brandSub.order-first{order:-1;font-size:11px;color:#6d28d9;font-weight:800;margin-bottom:2px}.logo{width:48px;height:48px;margin:0 auto}
.main{padding:10px}.top{padding:8px 10px;gap:8px}.searchWrap{max-width:100%;order:3;flex:1 1 100%}.top>.badge.info{order:2}
.stats{grid-template-columns:repeat(2,1fr)}.stat{min-height:70px;padding:7px 9px}.n{font-size:21px}
.grid,.grid2{gap:10px}.arow{grid-template-columns:32px 1fr auto auto;gap:6px;padding:6px 8px}.icon{width:32px;height:32px}.icon svg{width:18px;height:18px}
.process{grid-template-columns:20px 1fr auto;gap:6px}.process .bar{grid-column:1/-1}
.pieGrid{grid-template-columns:repeat(2,1fr)}.pieCard{justify-content:flex-start}.pieCard canvas{max-width:105px!important;max-height:105px!important}
.liveAlertsPanel .list{max-height:none}.sideInfo{display:block;padding-top:6px}.sideInfoCard{max-height:230px;margin:0 auto}.welcome{align-items:flex-start}.nav{flex-direction:column}.detailFacts{grid-template-columns:1fr}
}
@media(max-width:480px){.dashboardActions{width:100%;justify-content:stretch}.dashboardActions .btn{flex:1;text-align:center;justify-content:center}.welcome{display:grid;gap:8px}.welcomeUpdated{padding-left:0;border-left:0;text-align:left}}
</style></head><body data-page="{{ page }}">
<div class="overlay" id="sidebarOverlay"></div>
<div class="wrap"><aside class="side" id="sidebar"><div class="brand"><span class="brandSub order-first mobile-only">Lab Monitoring System</span><img class="logo" src="{{ logo }}" alt="College logo"><div class="brandText"><div class="brandMain">SIR C.R. REDDY<br>COLLEGE, ELURU</div><div class="brandSub desktop-only">Lab Monitoring System</div></div></div>
<a class="downloadBtn" href="{{ url_for('download_client') }}">+ Add System</a>
<div class="nav">
<a class="{{ 'on' if page=='dashboard' else '' }}" href="{{ url_for('dashboard') }}"><span class="menuIcon">{{ app_logo('dashboard')|safe }}</span>Dashboard</a>
<a class="{{ 'on' if page=='systems' else '' }}" href="{{ url_for('systems_page') }}"><span class="menuIcon">{{ app_logo('systems_menu')|safe }}</span>Systems</a>
<a class="{{ 'on' if page=='alerts' else '' }}" href="{{ url_for('alerts_page') }}"><span class="menuIcon">{{ app_logo('alerts_menu')|safe }}</span>Alerts<span class="navCount {{ 'zero' if active_alert_count==0 else '' }}" id="navAlertCount">{{ active_alert_count }}</span></a>
</div>
<div class="sideInfo"><img class="sideInfoCard" src="{{ url_for('static', filename='sidebar-branding.jpeg') }}" alt="Sir C.R. Reddy College, Eluru"></div></aside>
<div class="content-area"><header class="top">
<button type="button" class="menu-toggle" id="menuToggle" aria-label="Open menu"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
<form class="searchWrap" method="get" action="{{ url_for('dashboard') }}"><div class="searchBar"><span class="searchMagnifier"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3-3"/></svg></span><span class="searchSystemIcon">{{ app_logo('search')|safe }}</span><input type="text" name="q" value="{{ query }}" placeholder="Search systems..."></div></form>
<span class="badge info">Admin</span></header>
<main class="main">{{ body|safe }}</main><footer class="footer"><b>Sir C.R. Reddy College, Eluru</b><br>MCA Final Year Project &middot; Developed by Vignesh Kilambi</footer></div></div>
<style>.mobile-only{display:none}.desktop-only{display:block}@media(max-width:768px){.mobile-only{display:block}.desktop-only{display:none}}</style>
<script>
(function(){var s=document.getElementById('sidebar'),o=document.getElementById('sidebarOverlay'),t=document.getElementById('menuToggle');if(!s||!t)return;function close(){s.classList.remove('open');o.classList.remove('open')}function toggle(){s.classList.toggle('open');o.classList.toggle('open')}t.addEventListener('click',toggle);o.addEventListener('click',close);s.querySelectorAll('a').forEach(function(a){a.addEventListener('click',close)})})();
</script>
{% if page=='dashboard' %}<script>
(function(){
var charts={},pollMs=5000;
function parseDashData(doc){var el=doc.getElementById('dash-data');if(!el)return null;try{return JSON.parse(el.textContent)}catch(e){return null}}
function smoothHtml(el,html){if(!el||el.innerHTML===html)return;el.classList.add('updating');setTimeout(function(){el.innerHTML=html;el.classList.remove('updating')},120)}
function updateText(id,text){var el=document.getElementById(id);if(el&&el.textContent!==text)el.textContent=text}
function buildBar(el,data){if(!el)return;if(charts.bar){charts.bar.data.datasets[0].data=[data.total,data.online,data.alerts];charts.bar.update('none');return}charts.bar=new Chart(el,{type:'bar',data:{labels:['Systems','Online','Alerts'],datasets:[{data:[data.total,data.online,data.alerts],backgroundColor:['#ffcc00','#6d28d9','#ef4444'],borderRadius:6,barThickness:28}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,ticks:{font:{size:10}}},x:{ticks:{font:{size:10}}}}}})}
function buildPie(id,data){var el=document.getElementById(id);if(!el)return;var cfg=id==='systemPie'?{labels:['Normal','Online','Alerts'],values:[data.normal,data.online,data.alert_systems],colors:['#ffcc00','#22c55e','#6d28d9']}:{labels:data.process_labels,values:data.process_counts,colors:data.process_colors};
if(charts[id]){charts[id].data.labels=cfg.labels;charts[id].data.datasets[0].data=cfg.values;charts[id].data.datasets[0].backgroundColor=cfg.colors;charts[id].update('none');return}
charts[id]=new Chart(el,{type:'doughnut',data:{labels:cfg.labels,datasets:[{data:cfg.values,backgroundColor:cfg.colors,borderWidth:0}]},options:{responsive:true,maintainAspectRatio:true,plugins:{legend:{display:false}},cutout:'65%'}})}
function initCharts(data){buildBar(document.getElementById('barChart'),data);buildPie('systemPie',data);buildPie('processPie',data)}
function applySections(doc){['dash-search','dash-welcome','dash-stats','dash-alerts','dash-processes','dash-systems'].forEach(function(id){var n=doc.getElementById(id),c=document.getElementById(id);if(n&&c)smoothHtml(c,n.innerHTML)});var badge=document.getElementById('navAlertCount'),nb=doc.getElementById('navAlertCount');if(badge&&nb){badge.textContent=nb.textContent;badge.className=nb.className}var pies=document.querySelector('#dash-pies .pieGrid'),np=doc.querySelector('#dash-pies .pieGrid');if(pies&&np){var legs=pies.querySelectorAll('.legend'),nlegs=np.querySelectorAll('.legend');for(var i=0;i<nlegs.length;i++){if(legs[i])smoothHtml(legs[i],nlegs[i].innerHTML)}}}
function refresh(){var url=window.location.pathname+window.location.search;fetch(url,{headers:{'X-Requested-With':'XMLHttpRequest'}}).then(function(r){return r.text()}).then(function(html){var doc=new DOMParser().parseFromString(html,'text/html'),data=parseDashData(doc);if(!data)return;applySections(doc);updateText('lastUpdatedText',data.time);updateText('lastUpdatedDate',data.date);initCharts(data)}).catch(function(){})}
var bootEl=document.getElementById('dash-data');if(bootEl){try{initCharts(JSON.parse(bootEl.textContent))}catch(e){}}setInterval(refresh,pollMs);
})();
</script>{% endif %}
</body></html>
"""


def now():
    return datetime.now()


def ftime(dt):
    return dt.strftime("%I:%M %p")


def fdate(dt):
    return dt.strftime("%d %b %Y")


def duration_text(started_at, ended_at=None):
    seconds = max(0, int(((ended_at or now()) - started_at).total_seconds()))
    if seconds < 60:
        return f"{seconds}s"
    minutes, seconds = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {seconds}s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes}m"


def is_online(system):
    last_seen = system.get("last_seen_at")
    if not last_seen:
        return False
    return now() - last_seen <= timedelta(seconds=ONLINE_TIMEOUT_SECONDS)


def system_status(system):
    if not is_online(system):
        return "offline"
    if system["alerts"]:
        return "alert"
    return "online"


def app_logo(kind):
    if kind == "dashboard":
        return """
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 11l8-6 8 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
            <path d="M7 10v8h10v-8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
        </svg>
        """
    if kind == "systems_menu":
        return """
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="4" y="5" width="16" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2"></rect>
            <path d="M9 19h6M12 15v4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
        </svg>
        """
    if kind == "alerts_menu":
        return """
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 4l8 14H4l8-14z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"></path>
            <path d="M12 9v4" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
            <circle cx="12" cy="16.5" r="1" fill="currentColor"></circle>
        </svg>
        """
    if kind == "youtube":
        return """
        <svg viewBox="0 0 48 48" aria-hidden="true">
            <rect x="5" y="10" width="38" height="28" rx="9" fill="#ff0000"></rect>
            <polygon points="21,18 21,30 31,24" fill="#ffffff"></polygon>
        </svg>
        """
    if kind == "chatgpt":
        return """
        <svg viewBox="0 0 48 48" aria-hidden="true">
            <rect x="5" y="5" width="38" height="38" rx="10" fill="#10a37f"></rect>
            <g fill="none" stroke="#ffffff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
                <path d="M24 11c3 0 5 1.7 6 4.1 3.3-.2 6 2.3 6 5.6 0 1.3-.4 2.4-1.1 3.4 1.8 2.8 1 6.5-1.8 8.3-1.1.7-2.2 1-3.5.9-1 2.3-3.2 3.9-5.7 3.9-2.6 0-4.9-1.5-5.9-3.8-3.2.2-6.1-2.2-6.1-5.6 0-1.3.4-2.4 1.1-3.5-1.9-2.8-1.1-6.7 1.8-8.5 1-.7 2.2-1 3.4-.9 1-2.4 3.3-4 5.8-4z"></path>
                <path d="M18 16l12 7"></path>
                <path d="M18 32l12-7"></path>
                <path d="M24 11v14"></path>
            </g>
        </svg>
        """
    if kind == "search":
        return """
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3" y="4" width="18" height="13" rx="2" fill="none" stroke="#6d28d9" stroke-width="2"></rect>
            <path d="M8 20h8" stroke="#6d28d9" stroke-width="2" stroke-linecap="round"></path>
        </svg>
        """
    if kind == "processes":
        return """
        <svg viewBox="0 0 48 48" aria-hidden="true">
            <rect x="8" y="8" width="14" height="14" rx="4" fill="none" stroke="#7c3aed" stroke-width="3"></rect>
            <rect x="26" y="8" width="14" height="14" rx="4" fill="none" stroke="#7c3aed" stroke-width="3"></rect>
            <rect x="8" y="26" width="14" height="14" rx="4" fill="none" stroke="#7c3aed" stroke-width="3"></rect>
            <rect x="26" y="26" width="14" height="14" rx="4" fill="none" stroke="#7c3aed" stroke-width="3"></rect>
        </svg>
        """
    return """
    <svg viewBox="0 0 48 48" aria-hidden="true">
        <rect x="6" y="6" width="36" height="36" rx="12" fill="#ef4444"></rect>
        <path d="M24 14v11" stroke="#fff" stroke-width="3" stroke-linecap="round"></path>
        <circle cx="24" cy="31" r="2.5" fill="#fff"></circle>
    </svg>
    """


def stat_logo(kind):
    if kind == "systems":
        return """
        <div class="statIcon" style="background:#efe9ff">
            <svg viewBox="0 0 48 48" aria-hidden="true">
                <rect x="10" y="11" width="28" height="18" rx="3" fill="none" stroke="#7c3aed" stroke-width="3"></rect>
                <path d="M18 36h12M24 29v7" stroke="#7c3aed" stroke-width="3" stroke-linecap="round"></path>
            </svg>
        </div>
        """
    if kind == "online":
        return """
        <div class="statIcon" style="background:#e9fcef">
            <svg viewBox="0 0 48 48" aria-hidden="true">
                <circle cx="24" cy="24" r="14" fill="#22c55e" opacity=".15"></circle>
                <circle cx="24" cy="24" r="11" fill="#22c55e"></circle>
                <path d="M19 24l3.4 3.6L29.5 20" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"></path>
            </svg>
        </div>
        """
    return """
    <div class="statIcon" style="background:#fff1f2">
        <svg viewBox="0 0 48 48" aria-hidden="true">
            <path d="M24 10l11 4v9c0 7.2-4.8 11.9-11 14-6.2-2.1-11-6.8-11-14v-9l11-4z" fill="none" stroke="#ef4444" stroke-width="3"></path>
            <path d="M24 18v8" stroke="#ef4444" stroke-width="3" stroke-linecap="round"></path>
            <circle cx="24" cy="30" r="2.2" fill="#ef4444"></circle>
        </svg>
    </div>
    """


def norm_alert(name):
    raw = str(name).strip()
    item = KNOWN.get(raw.lower())
    if item:
        return {"name": item[0], "icon": item[1], "desc": item[2], "logo": app_logo(item[1])}
    return {"name": raw, "icon": "AL", "desc": f"{raw} was detected in browser activity.", "logo": app_logo("other")}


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


def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=MEMORY")
    return conn


def init_db():
    with db_connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS systems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                last_seen_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alert_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                system_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (system_id) REFERENCES systems(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS monitoring_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                system_id INTEGER NOT NULL,
                msg TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (system_id) REFERENCES systems(id)
            )
            """
        )


def parse_db_time(value):
    return datetime.fromisoformat(value)


def ensure_system_row(conn, system_name, ts):
    conn.execute(
        "INSERT OR IGNORE INTO systems (name, last_seen_at) VALUES (?, ?)",
        (system_name, ts.isoformat()),
    )
    conn.execute(
        "UPDATE systems SET last_seen_at = ? WHERE name = ?",
        (ts.isoformat(), system_name),
    )
    return conn.execute("SELECT id FROM systems WHERE name = ?", (system_name,)).fetchone()["id"]


def load_from_db():
    lab_data.clear()
    alert_history.clear()
    with db_connect() as conn:
        for row in conn.execute("SELECT id, name, last_seen_at FROM systems ORDER BY name"):
            last_seen = parse_db_time(row["last_seen_at"])
            lab_data[row["name"]] = {
                "name": row["name"],
                "alerts": [],
                "history": [],
                "last_time": ftime(last_seen),
                "last_date": fdate(last_seen),
                "last_seen_at": last_seen,
                "detected_apps": [],
            }

        active_rows = conn.execute(
            """
            SELECT s.name AS system_name, a.name, a.started_at
            FROM alert_events a
            JOIN systems s ON s.id = a.system_id
            WHERE a.active = 1
            ORDER BY a.started_at
            """
        )
        for row in active_rows:
            system = lab_data.get(row["system_name"])
            if not system:
                continue
            started_at = parse_db_time(row["started_at"])
            alert = norm_alert(row["name"])
            system["alerts"].append(
                {
                    "name": alert["name"],
                    "icon": alert["icon"],
                    "desc": alert["desc"],
                    "logo": alert["logo"],
                    "time": ftime(started_at),
                    "date": fdate(started_at),
                    "started_at": started_at,
                }
            )
            system["detected_apps"] = [a["name"] for a in system["alerts"]]

        history_rows_db = conn.execute(
            """
            SELECT s.name AS system_name, h.msg, h.created_at
            FROM monitoring_history h
            JOIN systems s ON s.id = h.system_id
            ORDER BY h.created_at DESC
            """
        )
        for row in history_rows_db:
            system = lab_data.get(row["system_name"])
            if not system or len(system["history"]) >= 8:
                continue
            created_at = parse_db_time(row["created_at"])
            system["history"].append({"msg": row["msg"], "time": ftime(created_at), "date": fdate(created_at)})

        event_rows = conn.execute(
            """
            SELECT s.name AS system_name, a.name, a.started_at, a.ended_at, a.active
            FROM alert_events a
            JOIN systems s ON s.id = a.system_id
            ORDER BY a.started_at DESC
            LIMIT ?
            """,
            (ALERT_HISTORY_LIMIT,),
        )
        for row in event_rows:
            started_at = parse_db_time(row["started_at"])
            ended_at = parse_db_time(row["ended_at"]) if row["ended_at"] else None
            alert = norm_alert(row["name"])
            alert_history.append(
                {
                    "system": row["system_name"],
                    "name": alert["name"],
                    "icon": alert["icon"],
                    "desc": alert["desc"],
                    "logo": alert["logo"],
                    "started_at": started_at,
                    "ended_at": ended_at,
                    "active": bool(row["active"]),
                }
            )


def update_system(system_name, alerts):
    ts = now()
    system = lab_data.get(system_name, {"name": system_name, "alerts": [], "history": []})
    previous = {a["name"].lower(): a for a in system["alerts"]}
    current_keys = {a["name"].lower() for a in alerts}
    with db_connect() as conn:
        system_id = ensure_system_row(conn, system_name, ts)
        for key, old in previous.items():
            if key not in current_keys:
                conn.execute(
                    """
                    UPDATE alert_events
                    SET active = 0, ended_at = ?
                    WHERE system_id = ? AND lower(name) = ? AND active = 1
                    """,
                    (ts.isoformat(), system_id, key),
                )
        for alert in alerts:
            if alert["name"].lower() not in previous:
                conn.execute(
                    "INSERT INTO alert_events (system_id, name, started_at, active) VALUES (?, ?, ?, 1)",
                    (system_id, alert["name"], ts.isoformat()),
                )
    for key, old in previous.items():
        if key not in current_keys:
            for event in alert_history:
                if event["system"] == system_name and event["name"].lower() == key and event["active"]:
                    event["active"] = False
                    event["ended_at"] = ts
                    break
    system["last_time"] = ftime(ts)
    system["last_date"] = fdate(ts)
    system["last_seen_at"] = ts
    current_alerts = []
    for alert in alerts:
        old = previous.get(alert["name"].lower())
        started_at = old["started_at"] if old else ts
        item = {
            "name": alert["name"],
            "icon": alert["icon"],
            "desc": alert["desc"],
            "logo": alert["logo"],
            "time": ftime(started_at),
            "date": fdate(started_at),
            "started_at": started_at,
        }
        current_alerts.append(item)
        if not old:
            alert_history.insert(
                0,
                {
                    "system": system_name,
                    "name": alert["name"],
                    "icon": alert["icon"],
                    "desc": alert["desc"],
                    "logo": alert["logo"],
                    "started_at": ts,
                    "ended_at": None,
                    "active": True,
                },
            )
    system["alerts"] = current_alerts
    system["detected_apps"] = [a["name"] for a in current_alerts]
    msg = "No restricted activity detected." if not system["alerts"] else "Detected: " + ", ".join(a["name"] for a in system["alerts"])
    with db_connect() as conn:
        system_id = conn.execute("SELECT id FROM systems WHERE name = ?", (system_name,)).fetchone()["id"]
        conn.execute(
            "INSERT INTO monitoring_history (system_id, msg, created_at) VALUES (?, ?, ?)",
            (system_id, msg, ts.isoformat()),
        )
        conn.execute(
            """
            DELETE FROM monitoring_history
            WHERE system_id = ?
              AND id NOT IN (
                  SELECT id
                  FROM monitoring_history
                  WHERE system_id = ?
                  ORDER BY created_at DESC, id DESC
                  LIMIT 50
              )
            """,
            (system_id, system_id),
        )
    system["history"].insert(0, {"msg": msg, "time": ftime(ts), "date": fdate(ts)})
    system["history"] = system["history"][:8]
    del alert_history[ALERT_HISTORY_LIMIT:]
    lab_data[system_name] = system
    return system


def stats():
    systems = list(lab_data.values())
    total = len(systems)
    statuses = [system_status(s) for s in systems]
    online = sum(1 for status in statuses if status != "offline")
    alert_systems = sum(1 for s in systems if s["alerts"])
    offline = total - online
    return {"total": total, "online": online, "alert_systems": alert_systems, "offline": offline, "alerts": sum(len(s["alerts"]) for s in systems)}


def alert_rows():
    rows = []
    for s in lab_data.values():
        for a in s["alerts"]:
            rows.append({"system": s["name"], "system_key": quote_plus(s["name"]), "duration": duration_text(a["started_at"]), **a})
    return list(reversed(rows))


def history_rows():
    return [
        {
            **event,
            "system_key": quote_plus(event["system"]),
            "time": ftime(event["started_at"]),
            "date": fdate(event["started_at"]),
            "ended_time": ftime(event["ended_at"]) if event["ended_at"] else None,
            "ended_date": fdate(event["ended_at"]) if event["ended_at"] else None,
            "duration": duration_text(event["started_at"], event["ended_at"]),
        }
        for event in alert_history
    ]


def top_processes():
    counts = Counter()
    logos = {}
    for row in alert_rows():
        counts[row["name"]] += 1
        logos[row["name"]] = row["logo"]
    total = sum(counts.values()) or 1
    items = []
    for index, (name, count) in enumerate(counts.most_common(5), start=1):
        color = "#10a37f" if name == "ChatGPT" else "#ff0000" if name == "YouTube" else "#6d28d9"
        items.append({"rank": index, "name": name, "count": count, "percent": round((count / total) * 100), "logo": logos[name], "color": color})
    return items


def page(title, heading, body, current, query="", last_date="", last_time=""):
    active_alert_count = stats()["alerts"]
    return render_template_string(
        BASE,
        title=title,
        heading=heading,
        body=body,
        page=current,
        logo=url_for("static", filename="college-logo.png"),
        side_card=url_for("sidebar_card_image"),
        query=query,
        last_date=last_date,
        last_time=last_time,
        active_alert_count=active_alert_count,
        app_logo=app_logo,
    )


@app.template_filter("urlencode")
def urlencode_filter(value):
    return quote_plus(str(value))


@app.route("/download-client")
def download_client():
    return send_file(Path(app.root_path) / "client_monitor.py", as_attachment=True, download_name="client_monitor.py")


@app.route("/sidebar-card-image")
def sidebar_card_image():
    if SIDEBAR_CARD_IMAGE.exists():
        return send_file(SIDEBAR_CARD_IMAGE)
    return send_file(Path(app.root_path) / "static" / "college-logo.png")


@app.route("/data", methods=["POST"])
def receive():
    data = request.get_json(silent=True) or {}
    name = str(data.get("system", "Unknown System")).strip() or "Unknown System"
    system = update_system(name, parse_alerts(data))
    status = system_status(system)
    return jsonify({"status": "ok", "system": system["name"], "alerts": [a["name"] for a in system["alerts"]], "online": status != "offline", "system_status": status})


@app.route("/")
def dashboard():
    s = stats()
    rows = alert_rows()
    q = request.args.get("q", "").strip()
    systems = list(lab_data.values())
    if q:
        systems = [sys for sys in systems if q.lower() in sys["name"].lower()]
    processes = top_processes()
    body = render_template_string(
        """
        <script type="application/json" id="dash-data">{"total":{{ s.total }},"online":{{ s.online }},"alerts":{{ s.alerts }},"alert_systems":{{ s.alert_systems }},"normal":{{ s.total - s.alert_systems }},"time":"{{ t }}","date":"{{ d }}","process_labels":[{% for p in processes %}"{{ p.name }}"{% if not loop.last %},{% endif %}{% endfor %}],"process_counts":[{% for p in processes %}{{ p.count }}{% if not loop.last %},{% endif %}{% endfor %}],"process_colors":[{% for p in processes %}"{{ p.color }}"{% if not loop.last %},{% endif %}{% endfor %}]}</script>
        <div id="dash-search">{% if q %}
        <div class="panel searchInfo fade-update"><div class="head"><b>Search Results</b><span class="m">{{ systems|length }} systems found</span></div><div class="list">
        {% for sys in systems %}
            <a class="row" href="{{ url_for('details_page') }}?system={{ sys.name|urlencode }}"><div><div class="t">{{ sys.name }}</div><div class="sub">Last seen {{ sys.last_time }} on {{ sys.last_date }}</div></div><div class="badge {{ 'alert' if status_map.get(sys.name) == 'alert' else ('ok' if status_map.get(sys.name) == 'online' else 'offline') }}">{{ 'Alert' if status_map.get(sys.name) == 'alert' else ('Online' if status_map.get(sys.name) == 'online' else 'Offline') }}</div></a>
        {% else %}
            <div class="box"><div class="t">No systems matched "{{ q }}"</div></div>
        {% endfor %}
        </div></div>
        {% endif %}</div>
        <div id="dash-welcome" class="welcome card fade-update"><div class="welcomeMain"><img class="welcomeLogo" src="{{ logo }}" alt="College logo"><div class="welcomeText"><div class="t">Welcome, Admin</div><div class="sub">Monitor systems, alerts, and detected browser processes from one dashboard.</div></div></div><div class="welcomeUpdated"><div class="m">Last Updated</div><div class="t" id="lastUpdatedDate">{{ d }}</div><div class="sub" id="lastUpdatedText">{{ t }}</div></div></div>
        <div class="dashboardActions"><a class="btn p" href="{{ url_for('load_demo') }}">Load Demo Data</a><a class="btn" href="{{ url_for('clear_data') }}">Clear Data</a></div>
        <div id="dash-stats" class="stats fade-update">
            <a class="stat card" href="{{ url_for('systems_page') }}"><div class="metric"><div class="metric-icon" style="background:#fff7cf">{{ systems_icon|safe }}</div><div><div class="n">{{ s.total }}</div><div class="t">Total Systems</div><div class="m">All Lab Systems</div></div></div></a>
            <a class="stat card" href="{{ url_for('systems_page') }}"><div class="metric"><div class="metric-icon" style="background:#f2ebff">{{ online_icon|safe }}</div><div><div class="n">{{ s.online }}</div><div class="t">Active Systems</div><div class="m">Currently Online</div></div></div></a>
            <a class="stat card" href="{{ url_for('alerts_page') }}"><div class="metric"><div class="metric-icon" style="background:#fff0f1">{{ alerts_icon|safe }}</div><div><div class="n">{{ s.alerts }}</div><div class="t" style="color:#ef4444">Active Alerts</div><div class="m">Need Attention</div></div></div></a>
            <div class="stat card"><div class="metric"><div class="metric-icon" style="background:#fff7cf">{{ process_icon|safe }}</div><div><div class="n">{{ processes|length }}</div><div class="t">Top Processes</div><div class="m">Running Across Labs</div></div></div></div>
        </div>
        <div class="grid section-gap">
            <div id="dash-status" class="panel fade-update"><div class="head"><b>System Status Overview</b><span class="m">Live View</span></div><div class="chartBox"><canvas id="barChart"></canvas></div></div>
            <div id="dash-alerts" class="panel liveAlertsPanel fade-update"><div class="head"><b>Live Alerts</b><a href="{{ url_for('alerts_page') }}">View All</a></div><div class="list">
            {% for r in rows[:3] %}
                <a class="arow" href="{{ url_for('details_page') }}?system={{ r.system_key }}&alert={{ r.name|urlencode }}"><div class="icon">{{ r.logo|safe }}</div><div><div class="t">{{ r.name }} Detected</div><div class="sub">{{ r.system }} &middot; Active {{ r.duration }}</div></div><div class="m">{{ r.time }}</div><div class="badge alert high">HIGH</div></a>
            {% else %}
                <div class="emptyState"><div class="emptyIcon">&#10003;</div><div><div class="t">All systems clear</div><div class="sub">No active alerts require attention.</div></div></div>
            {% endfor %}
            </div></div>
        </div>
        <div class="grid2 section-gap">
            <div id="dash-processes" class="panel fade-update"><div class="head"><b>Top Running Applications</b><a href="{{ url_for('alerts_page') }}">View All</a></div><div class="list">
            {% for p in processes %}
                <div class="process"><div class="m" style="text-align:center">{{ p.rank }}</div><div class="titleLine"><span class="appMark">{{ p.logo|safe }}</span><span class="t">{{ p.name }}</span></div><div class="m">{{ p.count }}</div><div class="bar"><div class="fill" style="width:{{ p.percent }}%;background:{{ p.color }}"></div></div></div>
            {% else %}
                <div class="emptyState"><div class="emptyIcon info">i</div><div><div class="t">No applications detected</div><div class="sub">Detected applications will appear here.</div></div></div>
            {% endfor %}
            </div></div>
            <div id="dash-pies" class="panel fade-update"><div class="head"><b>Systems and Alerts</b><span class="m">Pie Charts</span></div><div class="pieGrid">
                <div class="pieCard"><canvas id="systemPie"></canvas><div class="legend"><div class="legendRow"><span class="legendLeft"><span class="dot yellow"></span>Normal</span><span>{{ s.total - s.alert_systems }}</span></div><div class="legendRow"><span class="legendLeft"><span class="dot green"></span>Online</span><span>{{ s.online }}</span></div><div class="legendRow"><span class="legendLeft"><span class="dot purple"></span>Alerts</span><span>{{ s.alert_systems }}</span></div></div></div>
                <div class="pieCard"><canvas id="processPie"></canvas><div class="legend">{% for p in processes[:3] %}<div class="legendRow"><span class="legendLeft"><span class="appMark">{{ p.logo|safe }}</span>{{ p.name }}</span><span>{{ p.percent }}%</span></div>{% else %}<div class="emptyState"><div class="emptyIcon info">i</div><div class="m">Awaiting application data</div></div>{% endfor %}</div></div>
            </div></div>
        </div>
        <div id="dash-systems" class="panel section-gap fade-update"><div class="head"><b>Systems</b><a href="{{ url_for('systems_page') }}">View Full List</a></div><div class="list">
        {% for sys in systems[:3] %}
            <a class="row" href="{{ url_for('details_page') }}?system={{ sys.name|urlencode }}"><div><div class="t">{{ sys.name }}</div><div class="sub">Last seen {{ sys.last_time }} on {{ sys.last_date }}</div><div class="badges">{% if sys.alerts %}{% for a in sys.alerts %}<span class="badge alert titleLine"><span class="appMark">{{ a.logo|safe }}</span>{{ a.name }}</span>{% endfor %}{% else %}<span class="badge ok">All clear</span>{% endif %}</div></div><div class="badge {{ 'alert' if status_map.get(sys.name) == 'alert' else ('ok' if status_map.get(sys.name) == 'online' else 'offline') }}">{{ 'Alert' if status_map.get(sys.name) == 'alert' else ('Online' if status_map.get(sys.name) == 'online' else 'Offline') }}</div></a>
        {% else %}
            <div class="box"><div class="t">No systems yet</div><div class="sub">Use Load Demo Data or post data to /data.</div></div>
        {% endfor %}
        </div></div>
        """,
        s=type("S", (), s),
        rows=rows,
        systems=systems,
        q=q,
        processes=processes,
        status_map={s["name"]: system_status(s) for s in lab_data.values()},
        d=fdate(now()),
        t=ftime(now()),
        logo=url_for("static", filename="college-logo.png"),
        systems_icon=stat_logo("systems"),
        online_icon=stat_logo("online"),
        alerts_icon=stat_logo("alerts"),
        process_icon=app_logo("processes"),
    )
    return page("Dashboard", "Dashboard", body, "dashboard", q, last_date=fdate(now()), last_time=ftime(now()))


@app.route("/systems")
def systems_page():
    filt = request.args.get("filter", "all")
    systems = list(lab_data.values())
    if filt == "online":
        systems = [s for s in systems if is_online(s)]
    if filt == "offline":
        systems = [s for s in systems if not is_online(s)]
    if filt == "alerts":
        systems = [s for s in systems if s["alerts"]]
    body = render_template_string(
        """
        <div class="actions">
            <a class="btn {{ 'p' if filt=='all' else '' }}" href="{{ url_for('systems_page') }}">All</a>
            <a class="btn {{ 'p' if filt=='online' else '' }}" href="{{ url_for('systems_page', filter='online') }}">Online</a>
            <a class="btn {{ 'p' if filt=='offline' else '' }}" href="{{ url_for('systems_page', filter='offline') }}">Offline</a>
            <a class="btn {{ 'p' if filt=='alerts' else '' }}" href="{{ url_for('systems_page', filter='alerts') }}">With Alerts</a>
        </div>
        <div class="panel"><div class="head"><b>Systems</b><span class="m">Click any system to open the detail page.</span></div><div class="list">
        {% for sys in systems %}
            <a class="row" href="{{ url_for('details_page') }}?system={{ sys.name|urlencode }}"><div><div class="t">{{ sys.name }}</div><div class="sub">Last seen {{ sys.last_time }} on {{ sys.last_date }}</div><div class="badges">{% if sys.alerts %}{% for a in sys.alerts %}<span class="badge alert titleLine"><span class="appMark">{{ a.logo|safe }}</span>{{ a.name }}</span>{% endfor %}{% else %}<span class="badge ok">All clear</span>{% endif %}</div></div><div class="badge {{ 'alert' if status_map.get(sys.name) == 'alert' else ('ok' if status_map.get(sys.name) == 'online' else 'offline') }}">{{ 'Alert' if status_map.get(sys.name) == 'alert' else ('Online' if status_map.get(sys.name) == 'online' else 'Offline') }}</div></a>
        {% else %}
            <div class="emptyState"><div class="emptyIcon info">i</div><div><div class="t">No systems in this view</div><div class="sub">Try another status filter or add a system.</div></div></div>
        {% endfor %}
        </div></div>
        """,
        systems=systems,
        filt=filt,
        status_map={s["name"]: system_status(s) for s in systems},
    )
    return page("Systems", "Systems", body, "systems")


@app.route("/alerts")
def alerts_page():
    rows = history_rows()
    body = render_template_string(
        """
        <div class="panel"><div class="head"><b>Recent Alert History</b><span class="m">Active and recently cleared alerts</span></div><div class="list">
        {% for r in rows %}
            <a class="arow" href="{{ url_for('details_page') }}?system={{ r.system_key }}&alert={{ r.name|urlencode }}"><div class="icon">{{ r.logo|safe }}</div><div><div class="t">{{ r.name }} Detected</div><div class="sub">{{ r.system }} &middot; Started {{ r.time }}{% if r.ended_time %} &middot; Ended {{ r.ended_time }}{% endif %} &middot; Duration {{ r.duration }}</div></div><div class="m duration">{{ 'Active ' ~ r.duration if r.active else 'Cleared' }}</div><div class="badge {{ 'alert' if r.active else 'offline' }} high">{{ 'ACTIVE' if r.active else 'ENDED' }}</div></a>
        {% else %}
            <div class="emptyState"><div class="emptyIcon">&#10003;</div><div><div class="t">No alert history yet</div><div class="sub">New detections will be recorded here with their system and duration.</div></div></div>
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
    system_alert_history = [row for row in history_rows() if row["system"] == system_name][:8]
    if not focused:
        for row in system_alert_history:
            if row["name"].lower() == focus:
                focused = row
                break
    status = system_status(sys)
    body = render_template_string(
        """
        <div class="detail">
            <div class="list">
                <div class="heroCard card"><img class="heroLogo" src="{{ logo }}"><div><div class="eyebrow">System Details</div><div class="t" style="font-size:24px">{{ sys.name }}</div><div class="sub">Current status, detected applications, alerts, and recent monitoring activity.</div><div class="badges"><span class="badge {{ 'alert' if status == 'alert' else ('ok' if status == 'online' else 'offline') }}">{{ 'Alert Active' if status == 'alert' else ('Online' if status == 'online' else 'Offline') }}</span><span class="badge info">Last seen {{ sys.last_time }} on {{ sys.last_date }}</span></div></div></div>
                <div class="panel"><div class="head"><b>Current Alerts</b></div><div class="list">
                {% for a in sys.alerts %}
                    <div class="box"><div class="t titleLine"><span class="appMark">{{ a.logo|safe }}</span>{{ a.name }}</div><div class="sub">{{ a.desc }}</div><div class="badges"><span class="badge alert">HIGH</span><span class="badge info">Started {{ a.time }}</span><span class="badge info">Active {{ duration_text(a.started_at) }}</span></div></div>
                {% else %}
                    <div class="emptyState"><div class="emptyIcon">&#10003;</div><div><div class="t">System is clear</div><div class="sub">No active alerts are currently detected.</div></div></div>
                {% endfor %}
                </div></div>
                <div class="panel"><div class="head"><b>Recent Alert History</b><a href="{{ url_for('alerts_page') }}">View All</a></div><div class="list">
                {% for a in system_alert_history %}
                    <div class="box"><div class="t titleLine"><span class="appMark">{{ a.logo|safe }}</span>{{ a.name }}</div><div class="sub">Started {{ a.time }}{% if a.ended_time %} &middot; Ended {{ a.ended_time }}{% endif %} &middot; Duration {{ a.duration }}</div><div class="badges"><span class="badge {{ 'alert' if a.active else 'offline' }}">{{ 'Active' if a.active else 'Cleared' }}</span></div></div>
                {% else %}
                    <div class="emptyState"><div class="emptyIcon info">i</div><div><div class="t">No previous alerts</div><div class="sub">Alert events for this system will appear here.</div></div></div>
                {% endfor %}
                </div></div>
                <div class="panel"><div class="head"><b>Recent Monitoring History</b></div><div class="list">{% for h in sys.history %}<div class="box"><div class="t">{{ h.msg }}</div><div class="sub">{{ h.time }} on {{ h.date }}</div></div>{% endfor %}</div></div>
            </div>
            <div class="list">
                <div class="panel"><div class="head"><b>System Summary</b></div><div class="detailFacts"><div class="fact"><div class="eyebrow">System Name</div><div class="t">{{ sys.name }}</div></div><div class="fact"><div class="eyebrow">Status</div><div class="t">{{ 'Alert Active' if status == 'alert' else ('Online' if status == 'online' else 'Offline') }}</div></div><div class="fact"><div class="eyebrow">Active Alerts</div><div class="t">{{ sys.alerts|length }}</div></div><div class="fact"><div class="eyebrow">Last Update</div><div class="t">{{ sys.last_time }}</div><div class="sub">{{ sys.last_date }}</div></div></div></div>
                <div class="panel"><div class="head"><b>Detected Applications</b></div><div class="list">{% for a in sys.alerts %}<div class="box"><div class="t titleLine"><span class="appMark">{{ a.logo|safe }}</span>{{ a.name }}</div><div class="sub">Currently detected &middot; Active {{ duration_text(a.started_at) }}</div></div>{% else %}<div class="emptyState"><div class="emptyIcon info">i</div><div><div class="t">No applications detected</div><div class="sub">Restricted applications are not active on this system.</div></div></div>{% endfor %}</div></div>
                {% if focused %}<div class="panel"><div class="head"><b>Selected Alert</b></div><div class="box"><div class="t titleLine"><span class="appMark">{{ focused.logo|safe }}</span>{{ focused.name }}</div><div class="sub">{{ focused.desc }}</div><div class="badges"><span class="badge {{ 'alert' if focused.active is not defined or focused.active else 'offline' }}">{{ 'Active' if focused.active is not defined or focused.active else 'Cleared' }}</span><span class="badge info">Started {{ focused.time }}</span>{% if focused.ended_time %}<span class="badge info">Ended {{ focused.ended_time }}</span>{% endif %}<span class="badge info">Duration {{ focused.duration if focused.duration is defined else duration_text(focused.started_at) }}</span></div></div></div>{% endif %}
                <div class="panel"><div class="head"><b>Quick Navigation</b></div><div class="list"><a class="box" href="{{ url_for('systems_page') }}"><div class="t">Back to Systems</div></a><a class="box" href="{{ url_for('alerts_page') }}"><div class="t">Back to Alerts</div></a><a class="box" href="{{ url_for('dashboard') }}"><div class="t">Back to Dashboard</div></a></div></div>
            </div>
        </div>
        """,
        sys=sys,
        focused=focused,
        system_alert_history=system_alert_history,
        status=status,
        duration_text=duration_text,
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
    with db_connect() as conn:
        conn.execute("DELETE FROM monitoring_history")
        conn.execute("DELETE FROM alert_events")
        conn.execute("DELETE FROM systems")
    lab_data.clear()
    alert_history.clear()
    return dashboard()


init_db()
load_from_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
