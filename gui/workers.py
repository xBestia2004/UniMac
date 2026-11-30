"""Background jobs. Everything slow runs in a QThread and talks back by signals."""
import traceback

from PySide6.QtCore import QThread, Signal, QObject


class LogBus(QObject):
    """App-wide log: every page writes here, the Log page shows it."""
    line = Signal(str)


LOG = LogBus()


class Job(QThread):
    progress = Signal(int, str)
    log = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, *args, parent=None):
        super().__init__(parent)
        self.fn, self.args = fn, args
        self.log.connect(LOG.line)

    def run(self):
        try:
            result = self.fn(self, *self.args)
            self.done.emit(result)
        except Exception as e:
            self.log.emit(traceback.format_exc())
            self.failed.emit(str(e))


def start(fn, *args, parent=None, on_done=None, on_failed=None, on_progress=None):
    """Run fn(job, *args) in a thread; fn reports via job.progress / job.log."""
    job = Job(fn, *args, parent=parent)
    if on_done:
        job.done.connect(on_done)
    if on_failed:
        job.failed.connect(on_failed)
    if on_progress:
        job.progress.connect(on_progress)
    job.finished.connect(job.deleteLater)
    job.start()
    return job
