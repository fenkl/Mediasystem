import re
import magic
import imghdr
import os
import cv2 as cv
import mimetypes
from pathlib import Path
from bs4 import BeautifulSoup
from backend.core.config import Config
import logging

config = Config()
log: logging.Logger = config.get_logger()


def schreibeHtmlDateium(file_path, pgid):
    """
    Ändert Ressourcenpfade (src, href) in einer HTML-Datei auf serverseitige Pfade um.
    Liest die angegebene HTML-Datei, modifiziert alle Ressourcenverweise auf einen neuen Serverpfad
    unter Verwendung der Profilgruppen-ID (pgid) und überschreibt die bestehende Datei.

    :param file_path: Pfad zur HTML-Datei.
    :param pgid: Profilgruppen-ID für den Ressourcenpfad.
    :return:
    """

    with open(file_path, "r", encoding="utf-8") as file:
        soup = BeautifulSoup(file, "html.parser")

    # Finden und Ändern aller relevanten 'src' und 'href' Attribute
    for tag in soup.find_all(["img", "script", "link"]):
        attr_name = 'src' if tag.name != 'link' else 'href'
        if tag.has_attr(attr_name):
            original_src = tag[attr_name]
            original_src = original_src.replace('../', '')
            if any(protocol in original_src for protocol in ["http://", "https://"]):
                continue
            # Entfernen des führenden Punktes und Schrägstrichs
            original_src = re.sub(r"^\.\/(.*)", r"\1", original_src)
            new_src = f"/api/mediapc/uploads?filename={original_src}&pgid={pgid}"
            tag[attr_name] = new_src

    # Datei anpassen
    with open(file_path, "w", encoding='utf-8') as file:
        file.write(str(soup))


def HtmlOrdnerOk(pfad: str, booGibHtmlDatei: bool = False):
    """
    Überprüft, ob im angegebenen Verzeichnis eine HTML-Datei existiert.
    :param pfad: Verzeichnispfad.
    :param booGibHtmlDatei: Gibt Pfad der HTML-Datei zurück, wenn True.
    :return: Boolean-Wert der Existenz und optional Pfad der HTML-Datei.
    """
    booHtmlDateivorhanden = False
    booHtmlDateirichtigbenannt = False
    PathHtmlDatei = ""
    pfad = Path(pfad)

    # Durch alle Dateien im gegebenen Verzeichnis iterieren
    for datei in pfad.iterdir():
        if datei.is_file():  # Überprüfen, ob es sich um eine Datei handelt
            if isthtmlDatei(datei):
                PathHtmlDatei = datei
                booHtmlDateivorhanden = True

                # TODO: Diese Prüfung reicht nicht
                # HTML-Dateiname soll gleiche Zeichenkette wie Ordnername enthalten
                log.debug(str(os.path.basename(datei)).split(".")[0].lower(), str(os.path.basename(pfad)).lower())
                if str(os.path.basename(datei)).split(".")[0].lower() in str(os.path.basename(pfad)).lower():
                    booHtmlDateirichtigbenannt = True
                    break
    if booGibHtmlDatei:
        return booHtmlDateivorhanden, booHtmlDateirichtigbenannt, PathHtmlDatei
    return booHtmlDateivorhanden


def isthtmlDatei(pfad: Path) -> bool:
    """
    Bestimmt, ob eine Datei HTML-Strukturen enthält.
    :param pfad: Pfad zur Datei.
    :return: Wahr, wenn HTML-Strukturen vorhanden sind.
    """
    if not str(pfad).endswith(".html"):
        return False
    try:
        # Öffnen der Datei und Lesen der ersten 1024 Zeichen
        with pfad.open('r', encoding='utf-8', errors='ignore') as file:
            text = file.read(1024)  # Lesen der ersten 1024 Zeichen

        # Überprüfen auf allgemeinere HTML-Strukturen
        if '<!DOCTYPE html>' in text or '<html' in text or '</html>' in text:
            return True
    except Exception as e:
        # Allgemeine Fehlerbehandlung für Lesefehler oder andere Probleme
        return False
    return False


def videolaenge(pfad):
    """
    Berechnet die Dauer eines Videos.
    :param pfad: Pfad zur Videodatei.
    :return: Dauer des Videos in Sekunden.
    """
    cap = cv.VideoCapture(pfad)
    fps = cap.get(cv.CAP_PROP_FPS)
    frame_count = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps
    return duration


def pruefeGueltigkeit(pfad: str):
    """
    Überprüft die Gültigkeit einer Datei basierend auf ihrem Typ.
    :param pfad: Pfad zur Datei.
    :return: Gültigkeit und Dateityp.
    """
    ungueltigeTypen = ["plain"]
    dateityp = pruefeDateityp(pfad)
    if dateityp in ungueltigeTypen:
        return False, dateityp
    return True, dateityp


def pruefeDateityp(pfad: str):
    """
    Bestimmt den Dateityp einer Datei.
    :param pfad: Pfad zur Datei.
    :return: Dateityp als String.
    """
    dicDateitypenuebersetzung = {"pptx": ["vnd.openxmlformats-officedocument.presentationml.presentation"],
                                 "ods": ["vnd.oasis.opendocument.spreadsheet"],
                                 "xlsx": ["vnd.openxmlformats-officedocument.spreadsheetml.sheet"],
                                 "odt": ["vnd.oasis.opendocument.text"],
                                 }
    if os.path.isdir(pfad):
        raise IsADirectoryError
    if isthtmlDatei(pfad):
        return "html"

    # Überprüfe die Dateiendung zuerst
    mimetypes.init()
    dateityp, encoding = mimetypes.guess_type(pfad)
    dateityp = dateityp.split("/")[1] # Nur den Typ holen
    if dateityp:
        for key, value_list in dicDateitypenuebersetzung.items():
            if dateityp in value_list:
                return key
        return dateityp

    img = imghdr.what(pfad)
    if img:
        return img
    dateityp = magic.from_file(pfad, mime=True).split("/")[1]

    for key, value_list in dicDateitypenuebersetzung.items():
        if dateityp in value_list:
            return key
    return dateityp


def dateigroesseIstNull(pfad: str):
    """
    Überprüft, ob die Dateigröße null ist.
    :param pfad: Pfad zur Datei.
    :return: Wahr, wenn Dateigröße 0 ist.
    """
    file_size = os.stat(pfad).st_size
    if file_size == 0:
        return True
    return False


def DateiendungAnhaengen(pfad: str, dateityp: str) -> str:
    """
    Fügt einer Datei die richtige Dateiendung hinzu.
    :param pfad: Ursprünglicher Pfad.
    :param dateityp: Dateityp zur Bestimmung der Endung.
    :return: Neuer Pfad mit Dateiendung.
    """
    ordner = os.path.dirname(pfad)
    dateiname = os.path.basename(pfad)
    # notwendig für z.B. "Datei.csv.jpg"
    dateiname = dateiname.replace(f".{dateityp}", "")
    dateiname = dateiname.replace(".", "_")

    # PDFs bilden eine Ausnahme, da sie in einen Ordner mit PNGs umgewandelt werden
    if dateityp != "pdf":
        dateiname = f"{dateiname}.{dateityp}"

    neuer_pfad = os.path.join(ordner, dateiname)
    return neuer_pfad



if __name__ == "__main__":
    basisPfad = Path("../../TestDaten").glob("*")

    for pfad in basisPfad:
        if os.path.isdir(pfad):
            continue
        gueltig, dateityp = pruefeGueltigkeit(str(pfad))

        log.info(f"{pfad} ----> {dateityp} -> Gültig: {gueltig}")
