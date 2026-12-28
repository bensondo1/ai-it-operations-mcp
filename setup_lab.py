"""Install a new private lab from pinned Windows archives."""
import hashlib, subprocess, sys
from urllib.request import urlretrieve
from lab import root

archives = [
    ('php.zip','https://windows.php.net/downloads/releases/php-8.3.38-nts-Win32-vs16-x64.zip','609140C75D5A7AF995AB350BE3F5A0013940B9C36BFB5D7396CE11C94A50CA03'),
    ('db.zip','https://archive.mariadb.org/mariadb-11.4.9/winx64-packages/mariadb-11.4.9-winx64.zip','802F9F40A9DCA774A3BA62F39C21093942954F178D6D7D458DC51453929BCDDA'),
    ('glpi.tgz','https://github.com/glpi-project/glpi/releases/download/12.0.3/glpi-12.0.3.tgz','7BE43A9B472DB86506975CCEF278E8F1F8164C556B399E057184DAE9FDEDCE02')]
if __name__=='__main__':
    root.mkdir(exist_ok=True)
    if (root/'data').exists():
        raise SystemExit('Existing instance. Use lab.py start instead.')
    for name,url,digest in archives:
        path=root/name
        if not path.exists(): urlretrieve(url,path)
        with path.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest().upper()!=digest:
                raise ValueError('Archive mismatch: '+name)
        dest=root/(path.stem+'-tmp')
        dest.mkdir(exist_ok=True)
        subprocess.run(['tar.exe','-xf',path,'-C',dest],check=True)
    extensions='curl gd intl mbstring mysqli openssl sodium zip fileinfo exif bz2 pdo_mysql'
    (root/'php-tmp/php.ini').write_text(f'extension_dir="{root}/php-tmp/ext"\n'+
        ''.join('extension='+e+'\n' for e in extensions.split())+'date.timezone=UTC\nmemory_limit=512M\n')
    for cmd in (['lab.py','install'],['seed.py'],['grant.py'],['configure.py'],['verify.py']):
        subprocess.run([sys.executable,*cmd],check=True)
