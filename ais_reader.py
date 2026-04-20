import json
import math
import time
import urllib.request
from datetime import datetime

# SeaHound - Marine AR vessel tracking
# Reads AIS data from Signal K and tracks vessels around Amoreena

SIGNALK_URL = "http://localhost:3000/signalk/v1/api/vessels"
SELF_VESSEL = "Amoreena"

def get_own_position():
    """Get Amoreena's current position from Signal K"""
    url = "http://localhost:3000/signalk/v1/api/vessels/self/navigation/position"
    with urllib.request.urlopen(url, timeout=5) as r:
        data = json.loads(r.read())
    return data['value']['latitude'], data['value']['longitude']

def dist_brg(lat1, lon1, lat2, lon2):
    """Calculate distance (nm) and bearing between two positions"""
    R = 6371
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(math.radians(lon2-lon1)/2)**2
    dist_nm = 2 * R * math.asin(math.sqrt(a)) * 0.539957
    y = math.sin(math.radians(lon2-lon1)) * math.cos(math.radians(lat2))
    x = math.cos(math.radians(lat1)) * math.sin(math.radians(lat2)) - math.sin(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.cos(math.radians(lon2-lon1))
    brg = (math.degrees(math.atan2(y, x)) + 360) % 360
    return round(dist_nm, 2), round(brg)

def get_vessels(my_lat, my_lon):
    """Fetch all AIS vessels from Signal K"""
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
            if lat and lon:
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

if __name__ == '__main__':
    print("🐾 SeaHound starting...")
    while True:
        try:
            my_lat, my_lon = get_own_position()
            vessels = get_vessels(my_lat, my_lon)
            print(f"\n{datetime.now().strftime('%H:%M:%S')} | Amoreena: {my_lat:.4f}, {my_lon:.4f} | {len(vessels)} vessels")
            print(f"  {'Name':<25} {'Dist':>8} {'Brg':>5} {'Kts':>5}  Type")
            print(f"  {'-'*65}")
            for v in vessels[:10]:
                print(f"  {v['name']:<25} {v['dist_nm']:>7}nm {v['bearing_from_us']:>4}° {v['sog_kts']:>5}  {v['type']}")
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(5)
