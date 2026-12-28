"""Historical ServiceNow analytics. Only derived fields leave the importer."""
from collections import Counter, defaultdict
from statistics import median
from typing import Literal
import json
from mcp.server.fastmcp import FastMCP
from import_uci import DATA

app=FastMCP("UCI ServiceNow incident history")
SOURCE="UCI 498, anonymized ServiceNow history, DOI 10.24432/C57S4H"

def select(month):
    if not DATA.exists():
        raise ValueError("Run import_uci.py before using this server.")
    rows=json.loads(DATA.read_text())
    if month is not None:
        rows=[r for r in rows if r['month']==month]
        if not rows: raise ValueError('No incidents opened in this month. Use YYYY-MM.')
    return rows

def metrics(rows):
    times=[r['close_minutes'] for r in rows if r['close_minutes'] is not None]
    return dict(incidents=len(rows),reassigned=sum(r['reassignments']>0 for r in rows),
                reopened=sum(r['reopens']>0 for r in rows),valid_close_intervals=len(times),
                median_hours_to_close=round(median(times)/60,2) if times else None)

@app.tool()
def incident_summary(month:str|None=None)->dict:
    """Real historical ServiceNow incidents, one latest event per ID. Optional opening month YYYY-MM. No live backlog or fix descriptions."""
    rows=select(month)
    return dict(source=SOURCE,opening_month=month,states=dict(Counter(r['state'] for r in rows)),
                **metrics(rows))

@app.tool()
def incident_breakdown(group_by:Literal['priority','category','month']='priority',
                       month:str|None=None,limit:int=15)->dict:
    """Group by latest priority, anonymized category or opening month. Closure includes waiting time. Never infer category names."""
    if not 1<=limit<=50: raise ValueError("Choose 1-50 groups")
    groups=defaultdict(list)
    for r in select(month): groups[r[group_by]].append(r)
    order=sorted(groups,key=lambda k:(-len(groups[k]),k)) if group_by=='category' else sorted(groups)
    return dict(source=SOURCE,group_by=group_by,total_groups=len(groups),
                groups=[dict(label=k,**metrics(groups[k])) for k in order[:limit]])

@app.tool()
def reassignment_analysis(month:str|None=None)->dict:
    """Compare closure times by reassignment count. Association is not evidence of causation."""
    rows=select(month)
    return dict(source=SOURCE,groups=[dict(reassignments=label,**metrics(group))
        for label,n in [('0',0),('1',1),('2+',2)]
        if (group:=[r for r in rows if min(r['reassignments'],2)==n])])

if __name__=='__main__': app.run(transport='stdio')
