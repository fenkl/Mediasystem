from backend import db
from flask_login import UserMixin


class Mitarbeiter(db.Model, UserMixin):
    __tablename__ = "0003_00_main"

    MAID = db.Column(db.Integer, primary_key=True)
    #anrede = db.Column(db.String(255))
    vorname = db.Column(db.String(255))
    nachname = db.Column(db.String(255))
    #funktionsbezeichnung = db.Column(db.String(255))
    FUNKTIONID = db.Column(db.Integer)
    username = db.Column(db.String(255))
    userpwd = db.Column(db.String(255))
    personalstatus = db.Column(db.String(255))
    geburtsdatum = db.Column(db.Date)
    geburtstagsfreigabe = db.Column(db.String(255))
    standort = db.Column(db.String(255))

    def get_id(self):
        return str(self.MAID)


class ProfilInhalt(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_profilplan"

    PID = db.Column(db.Integer, primary_key=True)
    PGID = db.Column(db.Integer)
    dateityp = db.Column(db.String(255))
    pfad = db.Column(db.String(255))
    dauer_sekunden = db.Column(db.Integer)
    auto_scroll = db.Column(db.Boolean)
    nummer_reihenfolge = db.Column(db.Integer)
    aktiv = db.Column(db.Integer)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)
    aktuellerStand = db.Column(db.Integer)


class Profilgruppe(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_profilgruppen"

    PGID = db.Column(db.Integer, primary_key=True)
    profilgruppenname = db.Column(db.String(255))
    inhaberMAID = db.Column(db.Integer)
    gruppenordner = db.Column(db.String(255))
    bearbZeit = db.Column(db.TIMESTAMP)


class MediaSystemBenutzer(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_benutzer"

    BENUTZERID = db.Column(db.Integer, primary_key=True)
    MAID = db.Column(db.Integer)
    multiprofiluser = db.Column(db.Integer)
    admin = db.Column(db.Integer)


class Clients(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_clients"

    CID = db.Column(db.Integer, primary_key=True)
    ip = db.Column(db.String(255))
    name = db.Column(db.String(255))
    aufloesung_breite = db.Column(db.Integer)
    aufloesung_hoehe = db.Column(db.Integer)
    bemerkung = db.Column(db.String(255))
    aktiv = db.Column(db.Integer)


class Clientgruppen(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_clientgruppen"

    CGID = db.Column(db.Integer, primary_key=True)
    clientgruppenname = db.Column(db.String(255))
    inhaberMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)


class ClientszuClientgruppen(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_clients_zu_clientgruppen"

    ZUORDID = db.Column(db.Integer, primary_key=True)
    CGID = db.Column(db.Integer)
    CID = db.Column(db.Integer)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)


class ClientgruppeZuProfilgruppe(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_clientgruppe_zu_profilgruppe"

    ZUORDID = db.Column(db.Integer, primary_key=True)
    CGID = db.Column(db.Integer)
    PGID = db.Column(db.Integer)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)


class Stationsrechte(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_stationsrechte"

    BID = db.Column(db.Integer, primary_key=True)
    CGID = db.Column(db.Integer)
    MAID = db.Column(db.Integer)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)


class Profilgruppenrechte(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_profilgruppenrechte"

    BID = db.Column(db.Integer, primary_key=True)
    PGID = db.Column(db.Integer)
    MAID = db.Column(db.Integer)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)


class LiveTicker(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_liveticker"

    LID = db.Column(db.Integer, primary_key=True)
    livetickername = db.Column(db.String(255))
    PGID = db.Column(db.Integer)
    text = db.Column(db.Text())
    zeit_ab = db.Column(db.DateTime)
    zeit_bis = db.Column(db.DateTime)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)


class LivetickerZuClientgruppen(db.Model):
    __bind_key__ = "projekt_db"
    __tablename__ = "0564_01_web_liveticker_zu_clientgruppen"

    ZUORDID = db.Column(db.Integer, primary_key=True)
    LID = db.Column(db.Integer)
    CGID = db.Column(db.Integer)
    bearbMAID = db.Column(db.Integer)
    bearbZeit = db.Column(db.TIMESTAMP)
