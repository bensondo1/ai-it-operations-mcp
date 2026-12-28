"""GLPI High-Level API v2.3, read-only client. No fallback to local data."""
import os, re
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit
import httpx
from mcp.server.fastmcp import FastMCP

app=FastMCP("GLPI REST live")
PATH="/api.php/v2.3/Assistance/Ticket"
MAX_TICKETS=10000

def pages(suffix=""):
    base=os.environ.get("GLPI_URL","").rstrip("/")
    token=os.environ.get("GLPI_ACCESS_TOKEN","").strip()
    url=urlsplit(base)
    if not url.hostname or url.query or url.fragment or url.username is not None or not token:
        raise ValueError("Set GLPI_URL and GLPI_ACCESS_TOKEN for the approved GLPI instance.")
    if url.scheme!="https" and not (url.scheme=="http" and url.hostname=="127.0.0.1"):
        raise ValueError("GLPI requires HTTPS except for loopback lab testing.")
    seen=set()
    expected=None
    with httpx.Client(headers={"Authorization":"Bearer "+token,"Accept":"application/json"},
                      timeout=30,trust_env=False,follow_redirects=False) as client:
        while True:
            try:
                r=client.get(base+PATH+suffix,params={"start":len(seen),"limit":100})
            except httpx.HTTPError:
                raise ValueError("GLPI connection failed. Check endpoint, TLS and network.") from None
            if r.status_code not in (200,206):
                raise ValueError(f"GLPI HTTP {r.status_code}. Check API v2.3, token and profile permissions.")
            try:
                rows=r.json()
            except ValueError:
                raise ValueError("GLPI did not return JSON.") from None
            if not isinstance(rows,list): raise ValueError("Unexpected GLPI collection.")
            span=re.fullmatch(r"(\d+)-(\d+)/(\d+)",r.headers.get("Content-Range",""))
            if not rows and not seen and r.status_code==200 and (not span or int(span[3])==0): return
            if suffix and not span and r.status_code==200 and len(rows)<100 and not seen:
                for entry in rows:
                    if entry.get('type')!='Solution' or entry['item']['items_id']!=int(suffix.split('/')[1]):
                        raise ValueError("Unexpected timeline entry")
                    yield entry['item']
                return
            if not span or not rows:
                raise ValueError("GLPI pagination missing or incomplete.")
            start,end,total=map(int,span.groups())
            if total>MAX_TICKETS: raise ValueError("More than 10,000 records. Narrow the GLPI profile scope.")
            if start!=len(seen) or end!=start+len(rows)-1 or end>=total or expected not in (None,total):
                raise ValueError("Inconsistent page boundaries. Retry.")
            expected=total
            for row in rows:
                if suffix:
                    if row.get('type')!='Solution' or row['item']['items_id']!=int(suffix.split('/')[1]):
                        raise ValueError("Unexpected timeline entry")
                    row=row['item']
                key=int(row['id'])
                if key in seen: raise ValueError("Duplicate record during pagination. Retry.")
                seen.add(key)
                if not row.get('is_deleted'): yield row
            if len(seen)==total: return

def snapshot():
    now=datetime.now(timezone.utc)
    states=Counter()
    overdue=[]
    missing=0
    for row in pages():
        state=int(row["status"]["id"])
        if state not in range(1,7): raise ValueError("Unexpected GLPI ticket status")
        states[state]+=1
        if state in (5,6): continue
        due=row["resolution_date"]
        if not due:
            missing+=1
            continue
        stamp=datetime.fromisoformat(due)
        if stamp.tzinfo is None: raise ValueError("GLPI deadline missing timezone.")
        if stamp<now:
            overdue.append(dict(ticket_id=int(row['id']),priority=int(row['priority']),
                                category_id=(row.get('category') or {}).get('id'),
                                minutes_late=int((now-stamp).total_seconds()//60)))
    overdue.sort(key=lambda t:(-t['priority'],-t['minutes_late'],t['ticket_id']))
    return dict(source='GLPI REST v2.3',as_of_utc=now.isoformat(),total=states.total(),
                active=sum(states[i] for i in range(1,5)),solved=states[5],closed=states[6],
                active_without_deadline=missing,overdue=len(overdue)),overdue

@app.tool()
def ticket_summary()->dict:
    """Current nondeleted GLPI tickets visible to this identity. Overdue means active past resolution_date, not contractual SLA compliance."""
    return snapshot()[0]

@app.tool()
def overdue_tickets(limit:int=5)->dict:
    """Live GLPI tickets past target, highest priority then most minutes late. No titles or personal details."""
    if not 1<=limit<=20: raise ValueError("Choose 1-20 tickets")
    summary,rows=snapshot()
    return dict(as_of_utc=summary['as_of_utc'],overdue=summary['overdue'],tickets=rows[:limit])

@app.tool()
def ticket_solutions(ticket_id:int)->dict:
    """Count recorded solution entries for a known GLPI ticket. Excludes free text, names and attachments."""
    if ticket_id<1: raise ValueError("Positive ticket ID required")
    records=list(pages(f"/{ticket_id}/Timeline/Solution"))
    return dict(ticket_id=ticket_id,solution_count=len(records),solution_ids=[int(x['id']) for x in records[:10]])

if __name__=='__main__': app.run(transport='stdio')
