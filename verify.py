"""Launch a real stdio MCP client and compare its answers with the original fixtures."""
import asyncio, sys, json
from collections import Counter
from pathlib import Path
import pymysql
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from lab import connect
from seed import NOW, examples

folder=Path(__file__).resolve().parent

async def test():
    with connect() as db, db.cursor() as c:
        c.execute("SHOW GRANTS")
        grants=[line[0].split(" ON ")[0] for line in c]
        assert sorted(grants)==['GRANT SELECT','GRANT USAGE']
        try:
            c.execute("SELECT id FROM glpi_users LIMIT 0")
        except pymysql.err.OperationalError as exc:
            assert exc.args[0]==1142
        else:
            raise AssertionError("Unexpected access to GLPI users")
    spec=json.loads((folder/'mcp.local.json').read_text())['mcpServers']['glpi-training']
    config=StdioServerParameters(command=spec['command'],args=spec['args'])
    async with stdio_client(config) as (r,w), ClientSession(r,w) as client:
        await client.initialize()
        names={t.name for t in (await client.list_tools()).tools}
        assert names=={'ticket_summary','overdue_tickets','previous_fixes'}
        async def call(name,**params):
            response=await client.call_tool(name,params)
            assert not response.isError,response.content
            return response.structuredContent or json.loads(response.content[0].text)
        rows=list(examples())
        late=sorted([x for x in rows if not x[6] and x[5]<NOW],key=lambda x:(-x[3],x[5],x[0]))
        summary=await call('ticket_summary')
        assert (summary['total'],summary['active'],summary['overdue'])==(1500,150,len(late))
        result=await call('overdue_tickets',limit=5)
        assert [r['id'] for r in result['tickets']]==[x[0] for x in late[:5]]
        for bucket in summary['topics']:
            topic=bucket['topic']
            group=[x for x in rows if x[1]==topic]
            assert bucket['total']==len(group)
            assert bucket['active']==sum(not x[6] for x in group)
            assert bucket['overdue']==sum(x[1]==topic for x in late)
            fixes=await call('previous_fixes',topic=topic)
            assert {(f['title'],f['resolution']):f['cases'] for f in fixes['fixes']}==Counter((x[2],x[7]) for x in group if x[6])
            if topic=='VPN': vpn=fixes
        for n in [0,21]:
            assert (await client.call_tool('overdue_tickets',{'limit':n})).isError
        report={'source':'Synthetic GLPI training tickets', 'ticket_summary':summary,
                'overdue_tickets':result,'previous_fixes':vpn}
        (folder/'results.json').write_text(json.dumps(report,indent=2))
        print('PASS',summary, result['tickets'][0],vpn)

if __name__=='__main__':
    asyncio.run(test())
