"""Separate fixed test selection and checking from execution and transport."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

from .catalog import PROBLEMS, Problem

LANGUAGES = frozenset({"python", "cpp", "java"})
ResultCode = Literal[
    "ok",
    "compilation_error",
    "runtime_error",
    "time_limit",
    "memory_limit",
    "output_limit",
    "infrastructure_error",
    "cancelled",
]


@dataclass(frozen=True)
class Job:
    version_id: UUID
    language: str
    source: str
    samples_only: bool

    def __post_init__(self):
        if self.version_id not in PROBLEMS or self.language not in LANGUAGES:
            raise ValueError("Unsupported immutable problem version or language")
        if type(self.samples_only) is not bool:
            raise ValueError("Case mode must be explicit")
        if not 0 < len(self.source.encode("utf-8")) <= 8192 or "\0" in self.source:
            raise ValueError("Source must be between 1 and 8192 UTF-8 bytes without NULs")


@dataclass(frozen=True)
class Execution:
    code: ResultCode
    stdout: bytes = b""
    stderr: bytes = b""


@dataclass(frozen=True)
class Verdict:
    status: str
    passed: int
    total: int
    failed_sample: int | None = None


class Executor(Protocol):
    def execute(
        self, job: Job, problem: Problem, stdin: bytes, cancelled: Callable[[], bool]
    ) -> Execution: ...


def matches_integer(stdout, expected):
    token = stdout.strip()
    return bool(re.fullmatch(rb"-?(?:0|[1-9][0-9]{0,18})", token)) and int(token) == expected


def evaluate(
    job: Job, executor: Executor, cancelled=lambda: False, *, private_cases=None
) -> Verdict:
    problem = PROBLEMS[job.version_id]
    cases = tuple(case for case in problem.cases if case.sample)
    if not job.samples_only:
        cases += (
            tuple(case for case in problem.cases if not case.sample)
            if private_cases is None
            else private_cases
        )
    for index, case in enumerate(cases):
        if cancelled():
            return Verdict("cancelled", index, len(cases))
        result = executor.execute(job, problem, case.stdin, cancelled)
        if cancelled() or result.code == "cancelled":
            return Verdict("cancelled", index, len(cases))
        visible_sample = index + 1 if case.sample else None
        if result.code != "ok":
            return Verdict(result.code, index, len(cases), visible_sample)
        if not matches_integer(result.stdout, case.expected):
            return Verdict("wrong_answer", index, len(cases), visible_sample)
    return Verdict("samples_passed" if job.samples_only else "accepted", len(cases), len(cases))
