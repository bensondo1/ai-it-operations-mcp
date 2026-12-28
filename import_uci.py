"""Build a minimal local incident snapshot from the UCI ServiceNow event log."""
import csv, hashlib, io, json, os, tempfile, zipfile
from datetime import datetime
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "BensonGLPILab"
DATA = ROOT / "incidents.json"
URL = "https://archive.ics.uci.edu/static/public/498/incident+management+process+enriched+event+log.zip"
SHA = "6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6"

def stamp(value):
    return datetime.strptime(value,"%d/%m/%Y %H:%M")

def build():
    ROOT.mkdir(exist_ok=True, parents=True)
    archive=ROOT/"uci.zip"
    if not archive.exists():
        urlretrieve(URL,archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA:
        raise ValueError("Archive changed. Check UCI source and hash.")
    latest={}
    with zipfile.ZipFile(archive) as z, z.open("incident_event_log.csv") as f:
        for i,r in enumerate(csv.DictReader(io.TextIOWrapper(f,encoding="utf8")),1):
            key=r["number"]
            rank=(stamp(r["sys_updated_at"]),int(r["sys_mod_count"]),i)
            if key not in latest or rank>latest[key][0]:
                latest[key]=(rank,r)
    if (i,len(latest))!=(141712,24918):
        raise ValueError("Unexpected UCI record counts")
    rows=[]
    for _,r in latest.values():
        start=stamp(r['opened_at'])
        duration=None
        if r['closed_at']!='?':
            minutes=int((stamp(r['closed_at'])-start).total_seconds()/60)
            if minutes>=0: duration=minutes
        rows.append(dict(month=start.strftime('%Y-%m'),category=r['category'] if r['category']!='?' else 'Unknown',
                         priority=r['priority'],state=r['incident_state'],reassignments=int(r['reassignment_count']),
                         reopens=int(r['reopen_count']),close_minutes=duration))
    with tempfile.NamedTemporaryFile('w',dir=ROOT,delete=False) as f:
        json.dump(rows,f)
    os.replace(f.name,DATA)
    print(i,'events;',len(rows),'incidents')
if __name__=="__main__":
    build()
