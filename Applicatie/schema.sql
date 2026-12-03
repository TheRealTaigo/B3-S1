PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS oefening (
  oefening_id TEXT PRIMARY KEY,
  naam        TEXT NOT NULL,
  instructie  TEXT
);

CREATE TABLE IF NOT EXISTS badge (
  badge_id   TEXT PRIMARY KEY,
  naam       TEXT NOT NULL,
  regel_code TEXT
);

CREATE TABLE IF NOT EXISTS gebruiker (
  account_code    TEXT PRIMARY KEY,
  gebruikersnaam  TEXT NOT NULL UNIQUE,
  wachtwoord_hash TEXT NOT NULL,
  onder_16        INTEGER NOT NULL DEFAULT 0 CHECK (onder_16 IN (0,1)),
  aangemaakt_op   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ouderaccount (
  account_code TEXT PRIMARY KEY,
  FOREIGN KEY (account_code) REFERENCES gebruiker(account_code) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS oudertoestemming (
  account_code        TEXT PRIMARY KEY,
  status              TEXT NOT NULL DEFAULT 'in_afwachting'
                      CHECK (status IN ('in_afwachting','bevestigd','ingetrokken')),
  geverifieerd_op     TEXT,
  ouder_account_code  TEXT NOT NULL,
  FOREIGN KEY (account_code)       REFERENCES gebruiker(account_code) ON DELETE CASCADE,
  FOREIGN KEY (ouder_account_code) REFERENCES ouderaccount(account_code)
);

CREATE TABLE IF NOT EXISTS voltooide_oefening (
  voltooiing_id      TEXT PRIMARY KEY,
  account_code       TEXT NOT NULL,
  oefening_id        TEXT NOT NULL,
  aantal_herhalingen INTEGER NOT NULL CHECK (aantal_herhalingen >= 0),
  voltooid_op        TEXT NOT NULL,
  sync_state         TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending','synced')),
  FOREIGN KEY (account_code) REFERENCES gebruiker(account_code) ON DELETE CASCADE,
  FOREIGN KEY (oefening_id)  REFERENCES oefening(oefening_id)
);

CREATE TABLE IF NOT EXISTS gebruiker_badge (
  account_code TEXT NOT NULL,
  badge_id     TEXT NOT NULL,
  behaald_op   TEXT NOT NULL,
  sync_state   TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending','synced')),
  PRIMARY KEY (account_code, badge_id),
  FOREIGN KEY (account_code) REFERENCES gebruiker(account_code) ON DELETE CASCADE,
  FOREIGN KEY (badge_id)     REFERENCES badge(badge_id)
);

CREATE TABLE IF NOT EXISTS abonnement (
  abonnement_id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_code  TEXT NOT NULL,
  gestart_op    TEXT NOT NULL,
  opgezegd_op   TEXT,
  eindigt_op    TEXT,
  FOREIGN KEY (account_code) REFERENCES gebruiker(account_code) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS een_actief_abonnement
  ON abonnement(account_code) WHERE eindigt_op IS NULL;