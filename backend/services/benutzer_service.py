import logging
from backend import db
from backend.db.models import MediaSystemBenutzer, Mitarbeiter
from backend.core.config import Config

config = Config()
log: logging.Logger = config.get_logger()


def get_employees():
    """Ruft eine Liste der aktuellen Mitarbeiter ab."""
    employees = Mitarbeiter.query.filter(
        Mitarbeiter.personalstatus == "eingestellt",
        Mitarbeiter.MAID != 0,
        ~Mitarbeiter.vorname.ilike('%test%'),
        ~Mitarbeiter.nachname.ilike('%test%')
    ).limit(100).all()

    return [
        {"MAID": emp.MAID, "vorname": emp.vorname, "nachname": emp.nachname}
        for emp in employees
    ]


def get_system_users():
    """Ruft eine Liste der Systembenutzer ab."""
    users = db.session.query(
        MediaSystemBenutzer.MAID,
        Mitarbeiter.vorname,
        Mitarbeiter.nachname,
        MediaSystemBenutzer.admin
    ).join(
        Mitarbeiter,
        MediaSystemBenutzer.MAID == Mitarbeiter.MAID
    ).limit(50).all()

    return [
        {
            "MAID": user.MAID,
            "vorname": user.vorname,
            "nachname": user.nachname,
            "role": "Admin" if user.admin else "Standard",
        }
        for user in users
    ]


def delete_system_user(maid):
    """Löscht einen Systembenutzer anhand der MAID."""
    try:
        user = MediaSystemBenutzer.query.filter_by(MAID=maid).first()
        if user:
            db.session.delete(user)
            db.session.commit()
            log.info(f"Systembenutzer mit MAID {maid} erfolgreich gelöscht.")
            return True
        log.warning(f"Löschen fehlgeschlagen: Systembenutzer mit MAID {maid} nicht gefunden.")
        return False
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Löschen des Systembenutzers (MAID: {maid}): {e}", exc_info=True)
        raise


def change_user_role(maid, is_admin):
    """Ändert die Rolle eines Systembenutzers."""
    try:
        user = MediaSystemBenutzer.query.filter_by(MAID=maid).first()
        if user:
            user.admin = is_admin
            db.session.commit()
            log.info(f"Rolle von Systembenutzer MAID {maid} auf {'Admin' if is_admin else 'Standard'} geändert.")
            return True
        log.warning(f"Rollenänderung fehlgeschlagen: Systembenutzer mit MAID {maid} nicht gefunden.")
        return False
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler bei Rollenänderung für MAID {maid}: {e}", exc_info=True)
        raise


def add_system_user(maid, is_admin):
    """Fügt einen neuen Systembenutzer hinzu."""
    try:
        if MediaSystemBenutzer.query.filter_by(MAID=maid).first() is not None:
            log.warning(f"Hinzufügen fehlgeschlagen: Systembenutzer mit MAID {maid} existiert bereits.")
            return None  # Existiert bereits

        new_user = MediaSystemBenutzer(MAID=maid, multiprofiluser=0, admin=is_admin)
        db.session.add(new_user)
        db.session.commit()
        log.info(f"Systembenutzer mit MAID {maid} (Admin: {is_admin}) erfolgreich hinzugefügt.")
        return new_user
    except Exception as e:
        db.session.rollback()
        log.error(f"Fehler beim Hinzufügen des Systembenutzers (MAID: {maid}): {e}", exc_info=True)
        raise


def search_system_users(search_query):
    """Sucht nach Systembenutzern."""
    if search_query.isdigit():
        query_filter = db.or_(
            MediaSystemBenutzer.MAID == search_query,
            Mitarbeiter.vorname.like(f"%{search_query}%"),
            Mitarbeiter.nachname.like(f"%{search_query}%")
        )
    else:
        query_filter = db.or_(
            Mitarbeiter.vorname.like(f"%{search_query}%"),
            Mitarbeiter.nachname.like(f"%{search_query}%")
        )

    results = db.session.query(
        MediaSystemBenutzer.MAID,
        Mitarbeiter.vorname,
        Mitarbeiter.nachname,
        MediaSystemBenutzer.admin
    ).join(
        Mitarbeiter,
        MediaSystemBenutzer.MAID == Mitarbeiter.MAID
    ).filter(query_filter).limit(100).all()

    return [
        {
            "MAID": user.MAID,
            "vorname": user.vorname,
            "nachname": user.nachname,
            "role": "Admin" if user.admin else "Standard"
        }
        for user in results
    ]


def search_employees(search_query):
    """Sucht nach Mitarbeitern."""
    if search_query.isdigit():
        query_filter = db.or_(
            Mitarbeiter.MAID == search_query,
            Mitarbeiter.vorname.like(f"%{search_query}%"),
            Mitarbeiter.nachname.like(f"%{search_query}%")
        )
    else:
        query_filter = db.or_(
            Mitarbeiter.vorname.like(f"%{search_query}%"),
            Mitarbeiter.nachname.like(f"%{search_query}%")
        )

    employees = Mitarbeiter.query.filter(
        Mitarbeiter.personalstatus == "eingestellt",
        query_filter,
        Mitarbeiter.MAID != 0
    ).limit(100).all()

    return [
        {"MAID": emp.MAID, "vorname": emp.vorname, "nachname": emp.nachname}
        for emp in employees
    ]

