#!/usr/bin/env python3
# Autor                  : Francisco Fenkl
# Datum 1. Version       : 03.07.2023, 17.05.2024 erweitert
# Grundsaetzliche Funktion:

import logging
import os
import re
from typing import Any

import boto3
from botocore.exceptions import ClientError
from flask import current_app

from backend.core.config import Config
from backend.core.constants import S3_MEDIA_BUCKET_PREFIX

config: Config = Config()
log: logging.Logger = config.get_logger()
base_dir = os.path.dirname(os.path.abspath(__file__))
s3_tmp_path = os.path.join(base_dir, "s3_tmp")  #current_app.config["S3_TMP_FOLDER"]



class S3Connection:
    def __init__(self, str_access_key: str, str_token: str, str_region: str = "eu-west-3",
                 boo_reraise_exceptions: bool = False, boo_test=False) -> None:
        self.__str_access_key: str = str_access_key
        self.__str_token: str = str_token
        self.__str_region: str = str_region
        self.__boo_raise: bool = boo_reraise_exceptions
        self.__conn_s3: boto3.client() = boto3.client(
            "s3",
            endpoint_url=os.getenv('S3_ENDPOINT', 'https://s3.example.com'),
            aws_access_key_id=str_access_key,
            aws_secret_access_key=str_token,
            verify=os.getenv('S3_VERIFY', 'False').lower() == 'true'
        )

    def list_buckets(self) -> list[str]:
        obj_response = self.__conn_s3.list_buckets()

        return [obj_bucket["Name"] for obj_bucket in obj_response["Buckets"]]

    def delete_bucket(self, str_bucket_name: str) -> bool:
        lst_buckets = self.list_buckets()
        if str_bucket_name not in lst_buckets:
            log.error("Bucket nicht da...")
            return False
        try:
            lst_files = self.list_files(str_bucket_name=str_bucket_name)
            for file in lst_files:
                self.delete_file(str_object_name=file, str_bucket_name=str_bucket_name)
            self.__conn_s3.delete_bucket(Bucket=str_bucket_name)
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def __download_all_bucket_files_in_tmp(self, str_bucket_name):
        try:
            s3_save_path = s3_tmp_path
            os.makedirs(os.path.join(s3_save_path, str_bucket_name), exist_ok=True)
            lst_files = self.list_files(str_bucket_name=str_bucket_name)
            for file in lst_files:
                str_save_path = os.path.join(s3_save_path, str_bucket_name, file)
                if len(file.split("/")) == 2:  # Ordner
                    os.makedirs(os.path.join(s3_save_path, str_bucket_name, file.split("/")[0]), exist_ok=True)
                self.download_file(str_object_name=file, str_bucket_name=str_bucket_name, str_save_path=str_save_path)
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def rename_bucket(self, str_original_bucket_name: str, str_new_bucket_name: str) -> bool:
        try:
            s3_save_path = os.path.join(s3_tmp_path, str_original_bucket_name)        #os.path.join(current_app.config["S3_TMP_FOLDER"], str_original_bucket_name)
            self.__create_bucket_if_not_exist(str_bucket_name=str_new_bucket_name)
            self.__download_all_bucket_files_in_tmp(str_bucket_name=str_original_bucket_name)
            for dirpath, dirnames, filenames in os.walk(s3_save_path):
                if dirpath != s3_save_path:
                    continue
                for filename in filenames:
                    self.upload_file(str_bucket_name=str_new_bucket_name, str_object_name=filename,
                                     str_filepath=os.path.join(s3_save_path, filename))
                for dirname in dirnames:
                    self.upload_directory(dir_path=os.path.join(s3_save_path, dirname),
                                          str_bucket_name=str_new_bucket_name)
            # shutil.rmtree(s3_save_path)
            self.delete_bucket(str_bucket_name=str_original_bucket_name)
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def __create_bucket_if_not_exist(self, str_bucket_name) -> bool:
        if str_bucket_name in self.list_buckets():
            return True

        try:
            self.__conn_s3.create_bucket(
                Bucket=str_bucket_name  #, CreateBucketConfiguration={"LocationContraint": self.__str_region}
            )
            return True
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def __assure_bucket_exists(self, str_bucket_name: str):
        int_count = 0
        while True:
            if self.__create_bucket_if_not_exist(str_bucket_name):
                break

            int_count += 1
            if int_count == 5:
                return False

    def upload_file(self, str_filepath: str, str_bucket_name: str, str_object_name: str = None) -> bool:
        self.__assure_bucket_exists(str_bucket_name)

        if str_object_name is None:
            str_object_name: str = os.path.basename(str_filepath)

        try:
            obj_response = self.__conn_s3.upload_file(str_filepath, str_bucket_name, str_object_name)
            return True
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e

            return False

    def download_file(self, str_object_name: str, str_bucket_name: str, str_save_path: str, log_error: bool = False) -> bool:
        self.__assure_bucket_exists(str_bucket_name)

        try:
            with open(str_save_path, "wb") as f:
                self.__conn_s3.download_fileobj(str_bucket_name, str_object_name, f)
            return True
        except ClientError as e:
            if log_error:
                log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e

            return False

    def list_files(self, str_bucket_name: str) -> list[str]:
        obj_response: dict[str, Any] = self.__conn_s3.list_objects(Bucket=str_bucket_name)
        lst_files = []
        try:
            lst_files: list[str] = [dic_file["Key"] for dic_file in obj_response["Contents"]]
        except KeyError:
            return lst_files
        return lst_files

    def delete_file(self, str_object_name: str, str_bucket_name: str) -> bool:
        lst_files = self.list_files(str_bucket_name=str_bucket_name)
        if str_object_name not in lst_files:
            log.error(f"Datei {str_object_name} existiert nicht")
            return False
        try:
            self.__conn_s3.delete_object(Bucket=str_bucket_name, Key=str_object_name)
            return True
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def upload_directory(self, dir_path: str, str_bucket_name: str) -> bool:
        self.__assure_bucket_exists(str_bucket_name)
        try:
            for root, dirs, files in os.walk(dir_path):
                if len(dirs) != 0:
                    log.error("Hier darf kein Unterordner enthalten sein!")
                    return False
                for filename in files:
                    file_path = os.path.join(root, filename)
                    # Hole den Ordnernamen eine Ebene tiefer
                    folder_name = file_path.split("/")[-2]
                    file_name = file_path.split("/")[-1]

                    # Erstelle den S3-Pfad
                    s3_path_name = os.path.join(folder_name, file_name)
                    self.upload_file(file_path, str_bucket_name, s3_path_name)
            return True
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def download_directory(self, str_bucket_name: str, dir_path: str) -> bool:
        self.__assure_bucket_exists(str_bucket_name)
        try:
            s3_files = self.list_files(str_bucket_name)
            directory_files = []
            for s3_file in s3_files:
                parts = s3_file.split("/")
                if len(parts) != 2:
                    continue
                directory_files.append(s3_file)

            for directory_file in directory_files:
                if directory_file.split("/")[0] != dir_path.split("/")[-1]:
                    continue
                os.makedirs(dir_path, exist_ok=True)
                str_save_path = os.path.join(dir_path, directory_file.split("/")[-1])
                self.download_file(str_object_name=directory_file, str_bucket_name=str_bucket_name,
                                   str_save_path=str_save_path)
            return True
        except ClientError as e:
            log.error(e, exc_info=True)
            if self.__boo_raise:
                raise e
            return False

    def download_bucket(self, str_bucket_name: str, local_path: str) -> bool:
        """
        Lädt den gesamten Inhalt eines Buckets rekursiv in einen lokalen Ordner herunter.
        """
        # 1. Prüfen, ob Bucket existiert (optional, da list_files auch Fehler wirft, aber sauberer)
        if str_bucket_name not in self.list_buckets():
            log.error(f"Bucket '{str_bucket_name}' existiert nicht und kann nicht heruntergeladen werden.")
            return False

        try:
            # 2. Alle Dateien im Bucket auflisten
            lst_files = self.list_files(str_bucket_name=str_bucket_name)

            if not lst_files:
                log.info(f"Bucket {str_bucket_name} ist leer.")
                return True

            # 3. Iterieren und herunterladen
            for str_key in lst_files:
                # Vollen lokalen Pfad erstellen
                # os.path.normpath sorgt dafür, dass Slashes unter Windows korrekt in Backslashes umgewandelt werden
                full_save_path = os.path.normpath(os.path.join(local_path, str_key))

                # Verzeichnisstruktur lokal anlegen, falls nicht vorhanden
                os.makedirs(os.path.dirname(full_save_path), exist_ok=True)

                # Falls der Key auf "/" endet, ist es in S3 ein Ordner-Platzhalter.
                # Das Verzeichnis haben wir mit makedirs schon erstellt.
                if str_key.endswith("/"):
                    continue

                # Einzeldatei herunterladen
                self.download_file(
                    str_object_name=str_key,
                    str_bucket_name=str_bucket_name,
                    str_save_path=full_save_path
                )

            return True

        except ClientError as e:
            log.error(f"AWS ClientError beim Download des Buckets {str_bucket_name}: {e}", exc_info=True)
            if self.__boo_raise:
                raise e
            return False
        except Exception as e:
            log.error(f"Allgemeiner Fehler beim Download des Buckets {str_bucket_name}: {e}", exc_info=True)
            return False
    def delete_directory(self):
        # TODO
        pass

    @staticmethod
    def clean_bucketname(name):
        # Ersetze ungültige Zeichen durch Bindestriche
        try:
            cleaned_name = re.sub(r'[^a-zA-Z0-9.\-]', '-', name)
            cleaned_name = cleaned_name.lower()
        except Exception as e:
            log.error(e, exc_info=True)
            return name
        else:
            return cleaned_name



def get_s3_connection() -> S3Connection:
    """
    Erstellt eine S3Connection basierend auf der aktuellen Flask-App-Konfiguration.
    Muss innerhalb eines aktiven Request-Kontexts aufgerufen werden.
    """
    return S3Connection(
        str_access_key=current_app.config.get("STR_S3_ACCESS_KEY"),
        str_token=current_app.config.get("STR_S3_SECRET_KEY"),
        boo_reraise_exceptions=True,
        boo_test=current_app.config.get("TEST", False)
    )

def get_cleaned_bucketname(prefix: str, profilgruppenname: str) -> str:
    """
    Hilfsfunktion, um den korrekten und validen Bucketnamen zu generieren.
    """
    s3_conn = get_s3_connection()
    return s3_conn.clean_bucketname(f"{prefix}{profilgruppenname}")

def get_profile_bucket_name(gruppenordner: str) -> str:
    """
    Generiert den eindeutigen S3-Bucketnamen IMMER auf Basis des gesäuberten 'gruppenordner' (nicht des Anzeigenamens).
    """
    s3_conn = get_s3_connection()
    return s3_conn.clean_bucketname(f"{S3_MEDIA_BUCKET_PREFIX}{gruppenordner}")
