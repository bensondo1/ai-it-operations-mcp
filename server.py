"""Read-only tools for a fixed GLPI training snapshot."""
from typing import Literal
from mcp.server.fastmcp import FastMCP
from pymysql.cursors import DictCursor
from lab import connect

app = FastMCP("GLPI Training")
snapshot = "2026-06-30 17:00:00"
Topic = Literal["VPN","Email","Printer","Wi-Fi","Access","Hardware"]

def query(statement, *args):
    with connect() as db, db.cursor(DictCursor) as c:
        c.execute("SET time_zone='+00:00'")
        c.execute("START TRANSACTION READ ONLY")
        c.execute(statement,args)
        return list(c.fetchall())

def bounded(n):
    if not 1 <= n <= 20:
        raise ValueError("Choose 1 to 20 results")
    return n

@app.tool()
def ticket_summary() -> dict:
    """Synthetic June 2026 GLPI snapshot. Count incidents by topic and open tickets past their resolution deadlines."""
    rows = query("""SELECT topic, COUNT(*) total, SUM(status IN (1,2,3,4)) active,
        SUM(status IN (1,2,3,4) AND due < %s) overdue
        FROM training_cases GROUP BY topic ORDER BY total DESC,topic""",snapshot)
    for row in rows:
        for k in ('active','overdue'):
            row[k]=int(row[k])
    return dict(as_of_utc=snapshot, topics=rows,
                **{k:sum(row[k] for row in rows) for k in ('total','active','overdue')})

@app.tool()
def overdue_tickets(limit:int=5) -> dict:
    """Open simulated incidents past their resolution target. Highest priority first, then longest overdue. Limit 1-20."""
    rows=query("""SELECT id, topic, title, priority, TIMESTAMPDIFF(MINUTE,due,%s) minutes_late
        FROM training_cases WHERE status IN (1,2,3,4) AND due < %s
        ORDER BY priority DESC,due,id LIMIT %s""",snapshot,snapshot,bounded(limit))
    return dict(as_of_utc=snapshot,tickets=rows)

@app.tool()
def previous_fixes(topic:Topic,limit:int=5) -> dict:
    """Group closed training tickets by symptom and recorded fix. Cite example IDs. These examples do not establish effectiveness."""
    rows=query("""SELECT title, resolution, COUNT(*) cases, MIN(id) example_id
        FROM training_cases WHERE topic=%s AND status=6 AND resolution IS NOT NULL
        GROUP BY title,resolution ORDER BY cases DESC,example_id LIMIT %s""",topic,bounded(limit))
    return dict(topic=topic,fixes=rows)

if __name__=='__main__':
    app.run(transport='stdio')
