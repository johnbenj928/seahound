html = open('/home/admin/seahound/ar.html', 'w')

html.write("""<!DOCTYPE html>
<html><head><title>SeaHound AR</title>
<meta charset="utf-8">
<style>
* { margin:0; padding:0; box-sizing:border-box; }
body { background:#000; overflow:hidden; font-family:'Courier New',monospace; }
#vp { width:100vw; height:100vh; position:relative; overflow:hidden; }
#sky { position:absolute; top:0; left:0; right:0; height:60%; background:linear-gradient(to bottom,#1a6fba,#4db8ff,#87ceeb); }
#sun { position:absolute; top:8%; left:72%; width:60px; height:60px; background:radial-gradient(circle,#fffde7 30%,#fff9c4 60%,transparent); border-radius:50%; box-shadow:0 0 40px 20px rgba(255,255,200,0.4); }
#water { position:absolute; bottom:0; left:0; right:0; height:40%; background:linear-gradient(to bottom,#1a3a5c,#0d2137,#091929); }
#horizon { position:absolute; top:60%; left:0; right:0; height:3px; background:linear-gradient(to right,transparent,rgba(135,206,235,0.6),transparent); }
#hdr { position:absolute; top:0; left:0; right:0; padding:10px 16px; background:rgba(0,20,40,0.7); border-bottom:1px solid rgba(0,200,255,0.3); display:flex; justify-content:space-between; color:#00e5ff; font-size:13px; }
#hdgind { position:absolute; top:45px; left:50%; transform:translateX(-50%); background:rgba(0,20,40,0.8); border:1px solid rgba(0,200,255,0.4); color:#00e5ff; padding:4px 20px; font-size:14px; letter-spacing:3px; border-radius:3px; }
#xhair { position:absolute; top:58%; left:50%; transform:translate(-50%,-50%); width:40px; height:40px; border:2px solid rgba(0,200,255,0.5); border-radius:50%; }
.ret { position:absolute; transform:translate(-50%,-50%); cursor:pointer; }
.rbox { position:relative; border:2px solid #00e5ff; }
.rbox.moving { border-color:#ff4444; }
.rbox.ferry { border-color:#ffd600; }
.rbox.cargo { border-color:#ff6b35; }
.rlabel { position:absolute; top:calc(100% + 6px); left:50%; transform:translateX(-50%); white-space:nowrap; font-size:11px; color:#00e5ff; text-align:center; line-height:1.5; }
.rlabel.moving { color:#ff4444; }
.rlabel.ferry { color:#ffd600; }
.rlabel.cargo { color:#ff6b35; }
.rdetail { display:none; position:absolute; top:calc(100% + 50px); left:50%; transform:translateX(-50%); background:rgba(0,20,40,0.9); border:1px solid rgba(0,200,255,0.4); padding:8px 12px; font-size:11px; color:#00e5ff; white-space:nowrap; border-radius:3px; z-index:100; }
.ret:hover .rdetail { display:block; }
#status { position:absolute; bottom:0; left:0; right:0; padding:8px 16px; background:rgba(0,20,40,0.7); border-top:1px solid rgba(0,200,255,0.3); color:#00e5ff; font-size:12px; display:flex; justify-content:space-between; }
#keyhint { position:absolute; bottom:40px; right:16px; color:rgba(0,200,255,0.5); font-size:11px; text-align:right; }
#livebtn { position:absolute; top:10px; right:16px; background:rgba(0,20,40,0.8); border:1px solid rgba(0,200,255,0.4); color:#00e5ff; padding:4px 10px; font-size:11px; cursor:pointer; border-radius:3px; }
</style></head><body>
<div id="vp">
<div id="sky"></div><div id="sun"></div><div id="water"></div><div id="horizon"></div>
<div id="hdr">
<span style="font-size:16px;font-weight:bold;color:#4fc3f7">&#128062; SEAHOUND AR</span>
<span id="hdgdisp">HDG: 000.0&#176;</span>
<span id="posdisp">POS: --.---- ---.----</span>
<span id="vcnt">TARGETS: --</span>
<span id="tdisp">--:--:--</span>
</div>
<div id="hdgind">HDG 000&#176;</div>
<div id="xhair"></div>
<div id="targets"></div>
<div id="status">
<span id="mvdisp">MOVING: 0</span>
<span>SEAHOUND v1.0 | BAINBRIDGE ISLAND WA</span>
<span id="updisp">LAST UPDATE: --:--:--</span>
</div>
<div id="keyhint">&#8592; &#8594; Arrow keys to pan<br>LIVE = real heading</div>
<button id="livebtn" onclick="goLive()">LIVE HDG</button>
</div>
<script>
const API = 'http://100.108.77.90:8080/vessels';
const FOV = 120;
let ownHeading = 0;
let liveMode = false;
let vdata = null;

function goLive() {
    liveMode = !liveMode;
    document.getElementById('livebtn').textContent = liveMode ? 'MANUAL' : 'LIVE HDG';
}

document.addEventListener('keydown', function(e) {
    if (e.key === 'ArrowRight') { ownHeading = (ownHeading + 5) % 360; render(); }
    if (e.key === 'ArrowLeft') { ownHeading = (ownHeading - 5 + 360) % 360; render(); }
});

function cls(v) {
    if (v.sog_kts > 2) return 'moving';
    if (v.type === 'Passenger ship') return 'ferry';
    if (v.type === 'Cargo ship' || v.type === 'Tug' || v.type === 'Towing') return 'cargo';
    return '';
}

function sz(d) { return d<0.2?60:d<0.5?48:d<1?38:d<3?28:20; }
function vy(d) { return 60 - Math.min(d*1.5, 8); }

function render() {
    if (!vdata) return;
    document.getElementById('hdgdisp').textContent = 'HDG: ' + ownHeading.toFixed(1) + String.fromCharCode(176);
    document.getElementById('hdgind').textContent = 'HDG ' + Math.round(ownHeading) + String.fromCharCode(176);
    const W = window.innerWidth, H = window.innerHeight;
    const c = document.getElementById('targets');
    c.innerHTML = '';
    vdata.vessels.forEach(function(v) {
        let rel = v.bearing_from_us - ownHeading;
        if (rel > 180) rel -= 360;
        if (rel < -180) rel += 360;
        if (Math.abs(rel) > FOV/2) return;
        const x = W * (0.5 + rel/(FOV/2) * 0.5);
        const y = H * vy(v.dist_nm) / 100;
        const s = sz(v.dist_nm);
        const cl = cls(v);
        const el = document.createElement('div');
        el.className = 'ret';
        el.style.left = x + 'px';
        el.style.top = y + 'px';
        el.innerHTML =
            '<div class="rbox ' + cl + '" style="width:' + s + 'px;height:' + s + 'px"></div>' +
            '<div class="rlabel ' + cl + '">' + v.name + '<br>' + v.dist_nm + 'nm | ' + v.sog_kts + 'kts</div>' +
            '<div class="rdetail">MMSI: ' + v.mmsi + '<br>TYPE: ' + (v.type||'UNKNOWN') +
            '<br>BRG: ' + v.bearing_from_us + '&#176;<br>COG: ' + v.cog +
            '&#176;<br>SPD: ' + v.sog_kts + 'kts<br>DIST: ' + v.dist_nm + 'nm</div>';
        c.appendChild(el);
    });
}

async function refresh() {
    try {
        const res = await fetch(API);
        vdata = await res.json();
        if (liveMode) {
            const nr = await fetch('http://100.108.77.90:3000/signalk/v1/api/vessels/self/navigation/headingMagnetic');
            const nd = await nr.json();
            ownHeading = (nd.value * 180 / Math.PI + 360) % 360;
        }
        const moving = vdata.vessels.filter(v => v.sog_kts > 1).length;
        document.getElementById('posdisp').textContent = 'POS: ' + vdata.own_position.lat.toFixed(4) + ' ' + vdata.own_position.lon.toFixed(4);
        document.getElementById('vcnt').textContent = 'TARGETS: ' + vdata.vessel_count;
        document.getElementById('tdisp').textContent = new Date().toLocaleTimeString();
        document.getElementById('mvdisp').textContent = 'MOVING: ' + moving;
        document.getElementById('updisp').textContent = 'LAST UPDATE: ' + new Date(vdata.last_update).toLocaleTimeString();
        render();
    } catch(e) { console.error('SeaHound:', e); }
}

refresh();
setInterval(refresh, 5000);
</script></body></html>""")

html.close()
print("Done!")
