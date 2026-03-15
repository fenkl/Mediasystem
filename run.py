import argparse
import logging

# TODO: css in main fixen, z.B. einheitliche Tabellen
# TODO: Nur noch PDFs, Bilder, Videos und URLs als erlaubte Formate -> Konvertierungen weg!
# TODO: In Profilgruppen Proilelemente bei jeder Zellenänderung direkt versuchen zu speichern, speichernButton entfernen

def parse_args():
    obj_parser: argparse.ArgumentParser = argparse.ArgumentParser()
    obj_parser.add_argument("-v", "--verbose", help="erweiterte Ausgaben", action='store_true')
    obj_parser.add_argument("-l", "--log_to_stdout", help="Log in Konsole statt Syslog", action='store_true')
    obj_parser.add_argument("-t", "--test", help="Testmodus", action='store_true')
    obj_parser.add_argument("--docker", action="store_true", help="Wenn Anwendung im Dockercontainer ausgeführt wird.")
    parser_args = obj_parser.parse_args()
    return parser_args


if __name__ == "__main__":
    args = parse_args()
    from backend.core.config import Config

    # Config Start #
    global_logger_name = "mediasystem_web"
    config = Config()
    config.set_log_name(name=global_logger_name)
    if args.verbose:
        config.enable_debug_mode()
    if args.test:
        config.enable_test_mode()
    if args.log_to_stdout or args.docker:
        config.enable_log_to_stdout()
    if args.docker:
        config.enable_docker()
    config.recreate_logger()
    # Config Ende #

    # Logger holen #
    log: logging.Logger = config.get_logger()
    try:
        from backend import create_app
        app = create_app(test=args.test)
        if args.docker:
            from gevent.pywsgi import WSGIServer
            http_server = WSGIServer(('0.0.0.0', 26015), app)  # produktiv
            http_server.serve_forever()
        else:
            app.run(debug=args.test, host="0.0.0.0", port=5001)  # TEST, use_reloader=False für BackgroundScheduler
    except Exception as e:
        log.critical(f"Schwerer Fehler: {e}", exc_info=True)

