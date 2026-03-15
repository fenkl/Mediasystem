#!/usr/bin/python3
from flask import jsonify
import tempfile
import os
from pathlib import Path
from http import HTTPStatus as Status


__author__ = "Francisco Fenkl"

LST_EMPFAENGER_DEV_LOG_WARNING: list = os.getenv('LOG_RECEIVERS_WARNING', 'admin@example.com').split(',')
LST_EMPFAENGER_DEV_LOG_ERROR: list = os.getenv('LOG_RECEIVERS_ERROR', 'admin@example.com').split(',')
LST_EMPFAENGER_DEV_LOG_ERROR.extend(LST_EMPFAENGER_DEV_LOG_WARNING)
LST_EMPFAENGER_DEV_LOG_ERROR_TEST: list = os.getenv('LOG_RECEIVERS_TEST', 'admin@example.com').split(',')

S3_MEDIA_BUCKET_PREFIX: str = os.getenv('S3_BUCKET_PREFIX', 'mediasystem-')

# TODO: implementieren

def json_err(code: str, message: str, http_status: int):
    return jsonify(success=False, error={"code": code, "message": message}), http_status


def json_ok(**data):
    out = {"success": True}
    out.update(data)
    return jsonify(out), Status.CREATED


def safe_target_dir(base: Path, sub: str) -> Path:
    # verhindert Path Traversal über DB-Feld
    target = (base / sub).resolve()
    if not str(target).startswith(str(base.resolve()) + os.sep):
        raise ValueError("Invalid target directory")
    target.mkdir(parents=True, exist_ok=True)
    return target


def save_to_temp(upload, dirpath: Path) -> Path:
    # speichert in temp-Datei im Zielverzeichnis
    fd, tmp = tempfile.mkstemp(prefix="upload_", dir=str(dirpath))
    os.close(fd)
    upload.save(tmp)
    return Path(tmp)


