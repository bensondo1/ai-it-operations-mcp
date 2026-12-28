"""Build local Claude configurations without persisting credentials."""
from pathlib import Path
import json, sys

base=Path(__file__).resolve().parent
for mode,name,script in [('mcp','glpi-training','server.py'),('history','servicenow-history','history.py'),('live','glpi-live','live.py')]:
    spec={"type":"stdio","command":sys.executable,"args":[str(base/script)]}
    if mode=='live':
        spec['env']={k:'$'+'{'+k+'}' for k in ('GLPI_URL','GLPI_ACCESS_TOKEN')}
    (base/(mode+'.local.json')).write_text(json.dumps({"mcpServers":{name:spec}},indent=2))
