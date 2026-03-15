import subprocess
# import fitz  # weitere Abhängigkeiten: mupdf mupdf-tools
import os
import shutil
import logging
from pathlib import Path
from backend.core.config import Config
import glob

config: Config = Config()
log: logging.Logger = config.get_logger()


def konvertiere_pdf_zu_png(pdf_path: str, output_folder: str, dpi: int = 300, *, keep_pdf: bool = False,
                           timeout_sec: int = 120) -> bool:
    pdf = Path(pdf_path)
    if not pdf.exists():
        log.error(f"PDF nicht gefunden: {pdf}")
        return False
    if shutil.which("pdftoppm") is None:
        log.error("pdftoppm (poppler-utils) nicht gefunden")
        return False

    # Ausgabeverzeichnis konsistent erzeugen
    outdir = Path(f"{output_folder}_pdf_to_png")
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    prefix = outdir / "page"
    cmd = ["pdftoppm", "-png", "-r", str(dpi), str(pdf), str(prefix)]
    log.info(f"Führe \"{' '.join(cmd)}\" aus")
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired:
        log.error(f"pdftoppm Timeout nach {timeout_sec}s")
        # PDF bewusst NICHT löschen, damit man retryen kann
        return False
    except Exception as e:
        log.exception(f"pdftoppm Exception: {e}")
        return False

    if proc.returncode != 0:
        log.error(f"Fehler beim Konvertieren der PDF-Datei zu PNG-Format: {proc.stderr or proc.stdout}")
        return False

        # Sicherstellen, dass mindestens eine PNG erzeugt wurde
    pngs = sorted(glob.glob(str(outdir / "page-*.png"))) or sorted(glob.glob(str(outdir / "page.png")))
    if not pngs:
        log.error("Keine PNGs erzeugt, obwohl pdftoppm success gemeldet hat")
        return False

    # PDF optional löschen
    if not keep_pdf:
        try:
            os.remove(pdf)
        except OSError as e:
            log.warning(f"Konnte PDF nicht löschen: {e}")

    return True


if __name__ == "__main__":
    pdf_path = "../testdaten/Fachinformatiker_Ausbildungsrahmenplan.pdf"
    output_folder = "../testdaten/Fachinformatiker_Ausbildungsrahmenplan.pdf"
    konvertiere_pdf_zu_png(pdf_path, output_folder)
