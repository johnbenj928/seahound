import json
import math
import time
import threading
import urllib.request
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

# SeaHound - Marine AR vessel tracking server
SIGNALK_URL = "http://localhost:3000/signalk/v1/api/vessels"
SELF_VESSEL = "Amoreena"
PORT = 8080

# Shared state
vessel_cache = []
own_position = {}
last_update = None
cache_lock = threading.Lock()

def get_own_position():
    url = "http://localhost:3000/signalk/v1/api/vessels/self/navigation/position"
    with urllib.request.urlopen(url, timeout=5) as r:
        data = json.loads(r.read())
    return data['value']['latitude'], data['value']['longitude']

def dist_brg(lat1, lon1, lat2, lon2):
    R = 6371
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(math.radians(lon2-lon1)/2)**2
    dist_nm = 2 * R * math.asin(math.sqrt(a)) * 0.539957
    y = math.sin(math.radians(lon2-lon1)) * math.cos(math.radians(lat2))
    x = math.cos(math.radians(lat1)) * math.sin(math.radians(lat2)) - math.sin(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.cos(math.radians(lon2-lon1))
    brg = (math.degrees(math.atan2(y, x)) + 360) % 360
    return round(dist_nm, 2), round(brg)

def get_vessels(my_lat, my_lon):
    with urllib.request.urlopen(SIGNALK_URL, timeout=5) as r:
        data = json.loads(r.read())
    vessels = []
    for _, vessel in data.items():
        try:
            name = vessel.get('name', 'Unknown')
            if name == SELF_VESSEL:
                continue
            nav = vessel.get('navigation', {})
            pos = nav.get('position', {}).get('value', {})
            lat = pos.get('latitude')
            lon = pos.get('longitude')
            sog = (nav.get('speedOverGround', {}).get('value') or 0) * 1.94384
            cog = math.degrees(nav.get('courseOverGroundTrue', {}).get('value') or 0)
            ship_type = vessel.get('design', {}).get('aisShipType', {}).get('value', {}).get('name', '')
            mmsi = vessel.get('mmsi', '')
            if lat is not None and lon is not None and abs(lat) <= 90 and abs(lon) <= 180:
                dist, brg = dist_brg(my_lat, my_lon, lat, lon)
                vessels.append({
                    'name': name,
                    'mmsi': mmsi,
                    'lat': lat,
                    'lon': lon,
                    'dist_nm': dist,
                    'bearing_from_us': brg,
                    'sog_kts': round(sog, 1),
                    'cog': round(cog, 1),
                    'type': ship_type
                })
        except:
            pass
    vessels.sort(key=lambda x: x['dist_nm'])
    return vessels

def polling_loop():
    global vessel_cache, own_position, last_update
    print("🐾 SeaHound polling started...")
    while True:
        try:
            my_lat, my_lon = get_own_position()
            vessels = get_vessels(my_lat, my_lon)
            with cache_lock:
                vessel_cache = vessels
                own_position = {'lat': my_lat, 'lon': my_lon}
                last_update = datetime.utcnow().isoformat() + 'Z'
            print(f"{datetime.now().strftime('%H:%M:%S')} | {len(vessels)} vessels tracked")
        except Exception as e:
            print(f"Poll error: {e}")
        time.sleep(5)

class SeaHoundHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress request logs

    def do_GET(self):
        if self.path == '/vessels':
            with cache_lock:
                response = {
                    'own_position': own_position,
                    'last_update': last_update,
                    'vessel_count': len(vessel_cache),
                    'vessels': vessel_cache
                }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response, indent=2).encode())

        elif self.path == '/':
           try:
               with open('/home/admin/seahound/map.html', 'rb') as f:
                   content = f.read()
               self.send_response(200)
               self.send_header('Content-Type', 'text/html')
               self.end_headers()
               self.wfile.write(content)
           except Exception as e:
               self.send_response(500)
               self.end_headers()
        elif self.path == '/ar':
            try:
                with open('/home/admin/seahound/ar.html', 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html')
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                self.send_response(500)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    # Start polling in background thread
    t = threading.Thread(target=polling_loop, daemon=True)
    t.start()

    # Start web server
    server = HTTPServer(('0.0.0.0', PORT), SeaHoundHandler)
    print(f"🐾 SeaHound server running at http://100.108.77.90:{PORT}")
    print(f"   Vessel data: http://100.108.77.90:{PORT}/vessels")
    server.serve_forever()
