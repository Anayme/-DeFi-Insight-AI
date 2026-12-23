
import sys
import shutil
import subprocess
import threading

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = ROOT / "reports"
BACKUP_DIR = ROOT / "data" / "backup"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

LOCK = threading.Lock()

STATUS = {
    "running": False,
    "status": "idle",
    "current_step": None,
    "started_at": None,
    "finished_at": None,
    "error": None
}

PIPELINE = [
    "scripts/collect_coingecko.py",
    "scripts/collect_uniswap.py",
    "scripts/collect_growthepie.py",
    "scripts/preprocessing.py",
    "ml/train_prediction.py",
    "ml/train_anomaly.py",
    "ml/predict.py",
    "ml/evaluate_models.py",
    "scripts/init_database.py"
]


def now():

    return datetime.now(
        timezone.utc
    ).isoformat()


def get_status():

    with LOCK:
        return STATUS.copy()


def run_pipeline():

    try:

        log_file = REPORT_DIR / "refresh.log"

        with open(
            log_file,
            "w",
            encoding="utf-8"
        ) as log:

            for script in PIPELINE:

                with LOCK:
                    STATUS["current_step"] = script

                log.write(
                    f"\n=== {script} ===\n"
                )

                log.flush()

                subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / script)
                    ],
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                    timeout=600
                )

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H%M%S"
        )

        shutil.make_archive(
            str(BACKUP_DIR / f"datasets_{timestamp}"),
            "zip",
            root_dir=ROOT / "data",
            base_dir="raw"
        )

        with LOCK:
            STATUS["status"] = "success"

    except Exception as error:

        with LOCK:

            STATUS["status"] = "failed"
            STATUS["error"] = str(error)

    finally:

        with LOCK:

            STATUS["running"] = False
            STATUS["current_step"] = None
            STATUS["finished_at"] = now()


def start_refresh():

    with LOCK:

        if STATUS["running"]:
            return False

        STATUS.update({
            "running": True,
            "status": "running",
            "current_step": None,
            "started_at": now(),
            "finished_at": None,
            "error": None
        })

    worker = threading.Thread(
        target=run_pipeline,
        daemon=True
    )

    worker.start()

    return True
