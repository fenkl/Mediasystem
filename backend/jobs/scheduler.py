import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from backend.core.config import Config

global_logger_name = "mediasystem_cronscheduler"
config = Config()
config.set_log_name(name=global_logger_name)
config.enable_log_to_stdout()
config.enable_docker()
config.enable_logger_send_mail()
config.recreate_logger()

log: logging.Logger = config.get_logger()

# TODO: weiteren job, der auf im S3 doppelt liegende Dateien prüft

def create_scheduler():
    from backend import create_app
    from backend.jobs import crons

    app = create_app()

    def job_geburtstage():
        crons.holeGeburtstageHeute(app)

    scheduler = BlockingScheduler(timezone="Europe/Berlin")
    scheduler.add_job(
        job_geburtstage,
        trigger="cron",
        id="holeGeburtstageHeute",
        hour=0,
        minute=0,
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    return scheduler


def main():
    try:
        log.info("Erstelle Scheduler...")
        scheduler = create_scheduler()
        log.info("Scheduler erstellt")
        scheduler.start()  # blockiert bewusst im Vordergrund
    except Exception as e:
        log.critical(f"Schwerer Fehler beim Start des Schedulers: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
