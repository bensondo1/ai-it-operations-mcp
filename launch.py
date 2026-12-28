"""Start exactly one Claude MCP mode from this directory."""
from pathlib import Path
import getpass,os,shutil,subprocess,sys
from urllib.parse import urlsplit

base=Path(__file__).resolve().parent
def run():
    if sys.argv[1:] not in (['history'],['demo'],['live']):
        raise SystemExit("Usage: python launch.py history|demo|live")
    mode=sys.argv[1]
    os.chdir(base)
    claude=shutil.which("claude")
    if not claude: raise SystemExit("Install Claude Code first.")
    env=os.environ.copy()
    if mode=='live':
        url=input("Approved GLPI base URL (https://host, without api.php): ").strip().rstrip('/')
        parsed=urlsplit(url)
        if parsed.scheme!='https' or not parsed.hostname or parsed.username is not None or parsed.query or parsed.fragment:
            raise SystemExit('Use an HTTPS GLPI base URL without credentials or query.')
        env['GLPI_URL']=url
        env['GLPI_ACCESS_TOKEN']=getpass.getpass("Short-lived read-only GLPI OAuth access token: ").strip()
        if not env['GLPI_ACCESS_TOKEN']: raise SystemExit("Token required.")
        subprocess.run([sys.executable,'check_modes.py','live'],env=env,check=True)
    elif mode=='demo':
        subprocess.run([sys.executable,'lab.py','start'],check=True)
    config='mcp' if mode=='demo' else mode
    return subprocess.call([claude,'--strict-mcp-config','--mcp-config',str(base/(config+'.local.json'))],env=env)
if __name__=='__main__': sys.exit(run())
