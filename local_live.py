"""Use the existing private GLPI training lab through the live REST connector."""
from lab import connect, root, glpi, start
from pathlib import Path
import os, sys, time, subprocess as sp, secrets, shutil, socket
import httpx,json
def run():
    os.chdir(Path(__file__).resolve().parent)
    if sys.argv[1:] not in ([],['--check']):
        raise SystemExit('Usage: local_live.py [--check]')
    if not (root/'data').is_dir():
        raise SystemExit('Install the local GLPI lab first. See DEMO.md.')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',58437))
    start()
    print("Starting local GLPI REST API with synthetic tickets...",flush=True)
    secret,client,pw=[secrets.token_hex(32) for _ in range(3)]
    php=root/'php-tmp/php.exe'
    cmd=r"""require "vendor/autoload.php"; $kernel=new \Glpi\Kernel\Kernel(); $kernel->boot();
    [$s,$pw]=json_decode(stream_get_contents(STDIN));echo json_encode([(new GLPIKey())->encrypt($s),password_hash($pw,PASSWORD_DEFAULT)]);"""
    encrypted,hashed=json.loads(sp.check_output([php,'-r',cmd],input=json.dumps([secret,pw]).encode(),cwd=glpi))
    # Temporary integration fixture on the isolated synthetic instance only

    with connect('glpi') as db,db.cursor() as c:
        c.execute("select value from glpi_configs where context='core' and name='enable_hlapi'")
        old=c.fetchone()[0]
        c.execute("SELECT DATABASE(), name FROM glpi_profiles WHERE id=8")
        if c.fetchone()!=('glpi_ops','Read-Only'):
            raise SystemExit('Expected private GLPI lab with Read-Only profile.')
        c.execute("insert into glpi_users(name,password,is_active,authtype,profiles_id) values (%s,%s,1,1,8)",(client,hashed))
        uid=c.lastrowid
        c.execute("insert into glpi_profiles_users(users_id,profiles_id,entities_id,is_recursive) values (%s,8,0,1)",(uid,))
        c.execute("""insert into glpi_oauthclients(identifier,name,secret,redirect_uri,grants,scopes,allowed_ips)
          values (%s,'MCP local test',%s,'[]','["password"]','["api"]','127.0.0.1')""",(client,encrypted))
        c.execute("update glpi_configs set value='1' where name='enable_hlapi' and context='core'")
        db.commit()
    try:
        router=root/'local-live-router.php'
        router.write_text("""<?php
        if(!in_array(parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH),['/api.php/token','/api.php/v2.3/Assistance/Ticket','/api.php/v2.3/Assistance/Ticket/2/Timeline/Solution'])) {http_response_code(404);exit;}
        require 'index.php';""")
        os.environ['OPENSSL_CONF']=str(root/'php-tmp/extras/ssl/openssl.cnf')
        with (root/'local-live.log').open('w') as log:
            proc=sp.Popen([php,'-S','127.0.0.1:58437',router],cwd=glpi/'public',stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
        try:
            time.sleep(1)
            if proc.poll() is not None:
                raise SystemExit('GLPI did not start. Check local-live.log.')
            base='http://127.0.0.1:58437/api.php'
            h=httpx.Client(trust_env=False,timeout=60)
            r=h.post(base+'/token',data=dict(grant_type='password',username=client,password=pw,client_id=client,client_secret=secret,scope='api'))
            if r.status_code!=200:
                raise SystemExit(f'GLPI OAuth failed: HTTP {r.status_code}')
            token=r.json()['access_token']
            env={**os.environ,'GLPI_URL':base[:-8],'GLPI_ACCESS_TOKEN':token}
            print('Local API ready. Checking ticket #2 through glpi-live...',flush=True)
            import asyncio
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
            async def check():
                cfg=json.loads(Path('live.local.json').read_text())['mcpServers']['glpi-live']
                server=StdioServerParameters(command=cfg['command'],args=cfg['args'],
                    env={k:env[k] for k in ('GLPI_URL','GLPI_ACCESS_TOKEN')})
                async with stdio_client(server) as (read,write),ClientSession(read,write) as session:
                    await session.initialize()
                    result=await session.call_tool('ticket_solutions',{'ticket_id':2})
                    if result.isError or json.loads(result.content[0].text)['solution_count']!=1:
                        raise SystemExit('Ticket 2 did not match the local lab.')
            asyncio.run(check())
            print('PASS - GLPI REST and MCP connected. Ticket 2 has one solution.',flush=True)
            if '--check' not in sys.argv:
                sp.run([shutil.which('claude') or 'claude','--strict-mcp-config','--mcp-config',
                        str(Path('live.local.json').resolve())],env=env,check=True)
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait()
    finally:
        with connect('glpi') as db,db.cursor() as c:
            c.execute("update glpi_configs set value=%s where name='enable_hlapi' and context='core'",(old,))
            c.execute('delete from glpi_profiles_users where users_id=%s',(uid,))
            c.execute('delete from glpi_users where id=%s and name=%s',(uid,client))
            c.execute('delete from glpi_oauthclients where identifier=%s',(client,))
            db.commit()
    print("Local API stopped and temporary account removed.")

if __name__=="__main__": run()
