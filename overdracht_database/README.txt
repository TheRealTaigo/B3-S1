SPORTAPP DATABASE: OVERDRACHT

WAT IS HET
Een lokale SQLite-database met 8 tabellen. Het is een ontwerp uit ons ERD.

BESTANDEN
- schema.sql      : maakt alle tabellen
- seed_testdata.py: vult de database met 200 nepgebruikers (alleen om te testen) --> dit is de testdata

TABELLEN
- gebruiker, oefening, badge
- voltooide_oefening (een afgeronde set push-ups)
- gebruiker_badge (welke badge heeft wie)
- oudertoestemming, ouderaccount (voor gebruikers onder 16)
- abonnement (een periode waarin een account actief is)

HOE BOUW JE HEM OPNIEUW
1. sqlite3 db\sportapp.db
2. .read schema.sql
3. Vul oefening en badge in (zie schema.sql of seed_testdata.py)

BELANGRIJK VOOR AZURE
- TEXT wordt UNIQUEIDENTIFIER (id's) of NVARCHAR (tekst)
- datums worden DATETIME2
- onder_16 wordt BIT
- strftime (SQLite) bestaat niet in Azure, gebruik FORMAT of DATEPART

SYNCHRONISATIE
Rijen met sync_state = 'pending' worden naar de API gestuurd.
Daarna wordt de rij op 'synced' gezet.

VOOR DE API
- Wachtwoorden hashen (Argon2id)
- Parameterized queries (? of @naam), nooit tekst plakken
- Server-side controleren dat een gebruiker alleen eigen data ziet
.