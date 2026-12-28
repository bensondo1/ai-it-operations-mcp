"""Private Windows demo instance. No system service or web listener."""
import os, sys, time, subprocess as sp, secrets
from pathlib import Path
import pymysql

root = Path(os.environ['LOCALAPPDATA'])/'BensonGLPILab'
bin_dir = root/'db-tmp/mariadb-11.4.9-winx64/bin'
data = root/'data'
glpi = root/'glpi-tmp/glpi'
port = 53459

def password(name):
    f = root/(name+'.key')
    if not f.exists():
        with f.open('x') as out:
            out.write(secrets.token_hex(24))
    return f.read_text().strip()

def connect(name='ops_reader'):
    return pymysql.connect(host='127.0.0.1',port=port,user=name,password=password(name),
        database=None if name=='root' else 'glpi_ops',connect_timeout=3,read_timeout=10)

def start():
    if not data.exists():
        sp.run([bin_dir/'mariadb-install-db.exe',f'--datadir={data}',f'--port={port}',
                '--password='+password('root')],check=True)
    try:
        connect('root').close()
        return
    except pymysql.err.OperationalError as e:
        if e.args[0]!=2003: raise
    with (root/'db.log').open('ab') as log:
        sp.Popen([bin_dir/'mariadbd.exe','--no-defaults',f'--datadir={data}',f'--port={port}',
            '--bind-address=127.0.0.1','--console','--innodb-flush-log-at-trx-commit=2'],
            stdout=log, stderr=log, stdin=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW)
    for _ in range(60):
        time.sleep(.5)
        try:
            connect('root').close()
            return
        except pymysql.err.OperationalError:
            pass
    raise RuntimeError('Check db.log')

def install():
    with connect('root') as db, db.cursor() as c:
        c.execute('CREATE DATABASE IF NOT EXISTS glpi_ops CHARACTER SET utf8mb4')
        c.execute("CREATE USER IF NOT EXISTS 'glpi'@'127.0.0.1' IDENTIFIED BY %s",(password('glpi'),))
        c.execute("GRANT ALL ON glpi_ops.* TO 'glpi'@'127.0.0.1'")
    os.environ['OPENSSL_CONF']=str(root/'php-tmp/extras/ssl/openssl.cnf')
    result=sp.run([root/'php-tmp/php.exe','bin/console','db:install','-n','--no-telemetry',
        '--db-host=127.0.0.1',f'--db-port={port}','--db-user=glpi','--db-name=glpi_ops','--reconfigure',
        '--db-password='+password('glpi')],cwd=glpi)
    if result.returncode: raise SystemExit('GLPI install failed')

if __name__=='__main__':
    if sys.argv[1]=='stop':
        with connect('root') as db:
            db.cursor().execute('SHUTDOWN')
    else:
        start()
        print('MariaDB ready')
        if sys.argv[1]=='install': install()
