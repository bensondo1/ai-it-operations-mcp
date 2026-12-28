"""Generate a repeatable training snapshot in a fresh, dedicated GLPI lab."""
from datetime import datetime, timedelta
from random import Random
from lab import connect, password

NOW = datetime(2026, 6, 30, 17)
cases = {
    'VPN': [('VPN drops after sleep','Updated the VPN client and tested reconnect after sleep.'),
            ('VPN sign-in fails','Renewed the expired device certificate and verified sign-in.')],
    'Email': [('Mailbox stops syncing','Rebuilt the local mail cache and verified synchronization.'),
              ('Messages stuck in outbox','Removed an oversized attachment and verified delivery.')],
    'Printer': [('Print queue stalled','Cleared the stalled job and verified a test page.'),
                ('Printer shows offline','Updated the printer port and printed a test page.')],
    'Wi-Fi': [('Office Wi-Fi disconnects','Updated the wireless driver and verified roaming.'),
              ('Wi-Fi connected without internet','Renewed the DHCP lease and tested connectivity.')],
    'Access': [('Shared folder unavailable','Restored approved group membership and confirmed access.'),
               ('Account locked','Verified identity and completed the account recovery procedure.')],
    'Hardware': [('External screen blank','Replaced the display cable and tested both screens.'),
                 ('Laptop battery drains quickly','Replaced the failed battery and ran diagnostics.')]
}

def examples():
    rng = Random(42)
    for i in range(1500):
        topic = rng.choices(list(cases),[28,21,13,16,14,8])[0]
        title, fix = rng.choice(cases[topic])
        priority = rng.choices([2,3,4,5],[30,45,20,5])[0]
        active = i%10 == 0
        age = rng.randint(1, 48*60) if active else rng.randint(72*60,30*24*60)
        opened = NOW - timedelta(minutes=age)
        due = opened + timedelta(hours={2:48,3:24,4:8,5:4}[priority])
        solved = None if active else opened + timedelta(minutes=rng.randint(10,720))
        yield i+1,topic,title,priority,opened,due,solved,fix

if __name__=='__main__':
    with connect('glpi') as db, db.cursor() as c:
        c.execute("SET time_zone='+00:00'")
        c.execute('SELECT COUNT(*) FROM glpi_tickets')
        if c.fetchone()[0]: raise SystemExit('Tickets already present. Refusing to overwrite.')
        tickets, solutions = [], []
        for i,topic,title,p,opened,due,solved,fix in examples():
            tickets.append((i,topic+' | '+title,opened,opened,solved or opened,6 if solved else 2,
                            p,due,solved,solved,title))
            if solved: solutions.append((i,fix,solved))
        c.executemany("""INSERT INTO glpi_tickets
            (id,name,date,date_creation,date_mod,status,priority,time_to_resolve,solvedate,closedate,content)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",tickets)
        c.executemany("""INSERT INTO glpi_itilsolutions (itemtype,items_id,content,date_creation)
            VALUES ('Ticket',%s,%s,%s)""",solutions)
        db.commit()
    print(len(tickets),'tickets and',len(solutions),'solutions')
