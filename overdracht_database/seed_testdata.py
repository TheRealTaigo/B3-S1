import sqlite3, uuid, random
from datetime import datetime, timedelta

random.seed(42)
FMT = "%Y-%m-%d %H:%M:%S"
START, EIND = datetime(2026, 6, 1), datetime(2026, 11, 30)

con = sqlite3.connect("db/sportapp.db")
con.execute("PRAGMA foreign_keys = ON")
cur = con.cursor()

def datum_na(van):
    dagen = max(0, (EIND - van).days)
    return van + timedelta(days=random.randint(0, dagen),
                           hours=random.randint(7, 21),
                           minutes=random.randint(0, 59))

for i in range(200):
    acc = str(uuid.uuid4())
    aangemaakt = datum_na(START)
    cur.execute(
        "INSERT INTO gebruiker (account_code, gebruikersnaam, wachtwoord_hash, onder_16, aangemaakt_op) "
        "VALUES (?, ?, ?, ?, ?)",
        (acc, f"testgebruiker{i}", "nep-hash", 0, aangemaakt.strftime(FMT)))

    eerste = None
    for _ in range(random.randint(0, 15)):
        wanneer = datum_na(aangemaakt)
        if eerste is None or wanneer < eerste:
            eerste = wanneer
        cur.execute(
            "INSERT INTO voltooide_oefening VALUES (?, ?, 'pushup', ?, ?, 'pending')",
            (str(uuid.uuid4()), acc, random.randint(6, 10), wanneer.strftime(FMT)))

    if eerste:
        cur.execute("INSERT INTO gebruiker_badge VALUES (?, 'eerste_set', ?, 'pending')",
                    (acc, eerste.strftime(FMT)))

    if random.random() < 0.3:
        start_abo = datum_na(aangemaakt)
        opgezegd = eind = None
        if random.random() < 0.3:
            opgezegd = datum_na(start_abo)
            eind = opgezegd + timedelta(days=30)
        cur.execute(
            "INSERT INTO abonnement (account_code, gestart_op, opgezegd_op, eindigt_op) VALUES (?, ?, ?, ?)",
            (acc, start_abo.strftime(FMT),
             opgezegd.strftime(FMT) if opgezegd else None,
             eind.strftime(FMT) if eind else None))

con.commit()
con.close()
print("Klaar")