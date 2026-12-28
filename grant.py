from lab import connect, password

with connect('glpi') as db, db.cursor() as c:
    c.execute("""CREATE OR REPLACE SQL SECURITY DEFINER VIEW training_cases AS
        SELECT t.id, SUBSTRING_INDEX(t.name,' | ',1) topic, t.content title,
            t.priority, t.status, t.date opened, t.time_to_resolve due, t.solvedate solved,
            s.content resolution
        FROM glpi_tickets t LEFT JOIN glpi_itilsolutions s
            ON s.itemtype='Ticket' AND s.items_id=t.id
        WHERE t.is_deleted=0 AND t.id BETWEEN 1 AND 1500""")
with connect('root') as db, db.cursor() as c:
    c.execute("CREATE USER IF NOT EXISTS 'ops_reader'@'127.0.0.1' IDENTIFIED BY %s",(password('ops_reader'),))
    c.execute("GRANT SELECT ON glpi_ops.training_cases TO 'ops_reader'@'127.0.0.1'")
    # The private MariaDB distribution grants PUBLIC write access to test schemas.
    c.execute("SELECT db FROM mysql.db WHERE user='PUBLIC'")
    for (schema,) in c.fetchall():
        if schema in ('test',r'test\_%'):
            c.execute(f"REVOKE ALL PRIVILEGES ON `{schema}`.* FROM PUBLIC")
