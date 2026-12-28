"""Run a real MCP client against the selected mode. No Claude account needed."""
from pathlib import Path
import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

folder=Path(__file__).resolve().parent

async def check(mode):
    if mode not in ('history','live'): raise ValueError('Choose history or live')
    env={k:os.environ[k] for k in ('GLPI_URL','GLPI_ACCESS_TOKEN') if mode=='live' and k in os.environ}
    cfg=StdioServerParameters(command=sys.executable,args=[str(folder/(mode+'.py'))],env=env)
    async with stdio_client(cfg) as (r,w),ClientSession(r,w) as c:
        await c.initialize()
        names={t.name for t in (await c.list_tools()).tools}
        async def call(name,**kw):
            assert name in names
            result=await c.call_tool(name,kw)
            if result.isError: raise ValueError(result.content[0].text)
            return result.structuredContent or json.loads(result.content[0].text)
        if mode=='history':
            summary=await call('incident_summary')
            groups=await call('incident_breakdown')
            reassign=await call('reassignment_analysis')
            assert summary['states']=={'Closed':24918}
            assert sum(x['incidents'] for x in groups['groups'])==24918
            assert sum(x['incidents'] for x in reassign['groups'])==24918
            assert (await call('incident_summary',month='2016-03'))['incidents']==8995
            assert (await c.call_tool('incident_summary',{'month':'2030-01'})).isError
            (folder/'history-results.json').write_text(json.dumps([summary,groups,reassign],indent=2))
            print('PASS',summary)
        else:
            summary=await call('ticket_summary')
            assert summary['total']==summary['active']+summary['closed']+summary['solved']
            print('PASS',summary)
            if len(sys.argv)>2:
                print(await call('overdue_tickets',limit=2))
                print(await call('ticket_solutions',ticket_id=int(sys.argv[2])))

if __name__=='__main__': asyncio.run(check(sys.argv[1]))
