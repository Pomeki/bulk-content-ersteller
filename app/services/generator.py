from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from app.services.providers.base import TextProvider
from app.services.scoring.base import ScoringProvider, ScoreResult
from app.utils.file_saver import write_text
from app.utils.retry import with_retry


@dataclass
class Task:
    index: int
    keyword: str
    prompt: str


class GenerationRunner(QObject):
    progress = Signal(int, int)  # current, total
    message = Signal(str)
    error = Signal(str)
    finished = Signal()

    def __init__(self, *, out_dir: Path, max_parallel: int = 3) -> None:
        super().__init__()
        self._out_dir = out_dir
        self._pool = QThreadPool.globalInstance()
        self._pool.setMaxThreadCount(max_parallel)
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(
        self,
        *,
        tasks: list[Task],
        generator: TextProvider,
        scorer: ScoringProvider,
        reviser: TextProvider,
        min_score: int,
        max_revisions: int,
        generator_model: str,
        scorer_model: str,
        reviser_model: str,
    ) -> None:
        total = len(tasks)
        completed = 0

        def on_done(_: Optional[Exception] = None):
            nonlocal completed
            completed += 1
            self.progress.emit(completed, total)
            if completed >= total:
                self.finished.emit()

        for t in tasks:
            if self._cancelled:
                break
            worker = _Worker(
                task=t,
                out_dir=self._out_dir,
                generator=generator,
                scorer=scorer,
                reviser=reviser,
                min_score=min_score,
                max_revisions=max_revisions,
                generator_model=generator_model,
                scorer_model=scorer_model,
                reviser_model=reviser_model,
                on_message=self.message.emit,
            )
            worker.signals.error.connect(self.error.emit)
            worker.signals.done.connect(on_done)
            self._pool.start(worker)


class _Worker(QRunnable):
    class _Signals(QObject):
        error = Signal(str)
        done = Signal()

    def __init__(
        self,
        *,
        task: Task,
        out_dir: Path,
        generator: TextProvider,
        scorer: ScoringProvider,
        reviser: TextProvider,
        min_score: int,
        max_revisions: int,
        generator_model: str,
        scorer_model: str,
        reviser_model: str,
        on_message: Callable[[str], None],
    ) -> None:
        super().__init__()
        self.task = task
        self.out_dir = out_dir
        self.generator = generator
        self.scorer = scorer
        self.reviser = reviser
        self.min_score = min_score
        self.max_revisions = max_revisions
        self.generator_model = generator_model
        self.scorer_model = scorer_model
        self.reviser_model = reviser_model
        self.on_message = on_message
        self.signals = self._Signals()

    def run(self) -> None:
        try:
            text = with_retry(lambda: self.generator.generate(
                prompt=self.task.prompt,
                keyword=self.task.keyword,
                index=self.task.index,
                model=self.generator_model,
            ))
            attempt = 0
            while True:
                score_result = with_retry(lambda: self.scorer.score(
                    text=text,
                    prompt=self.task.prompt,
                    model=self.scorer_model,
                ))
                score = int(score_result.get("score", 0))
                self.on_message(
                    f"[{self.task.keyword} #{self.task.index}] Score: {score}"
                )
                if score >= self.min_score or attempt >= self.max_revisions:
                    write_text(self.out_dir, self.task.keyword, self.task.index, text)
                    break
                text = with_retry(lambda: self.reviser.revise(
                    text=text,
                    original_prompt=self.task.prompt,
                    model=self.reviser_model,
                ))
                attempt += 1
        except Exception as exc:  # noqa: BLE001
            self.signals.error.emit(str(exc))
        finally:
            self.signals.done.emit()


