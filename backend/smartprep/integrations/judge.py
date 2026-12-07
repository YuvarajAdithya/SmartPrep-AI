from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID


class JudgeUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class JudgeRequest:
    submission_id: str
    problem_version_id: str
    language: Literal["python", "cpp", "java"]
    source: str

    def __post_init__(self):
        UUID(self.submission_id)
        UUID(self.problem_version_id)
        if self.language not in {"python", "cpp", "java"}:
            raise ValueError("Unsupported language")
        if not self.source.strip() or len(self.source.encode("utf-8")) > 48000:
            raise ValueError("Source must contain 1 to 48000 bytes")


class JudgeGateway(Protocol):
    def submit(self, request: JudgeRequest) -> str: ...


class DisabledJudge:
    def submit(self, request: JudgeRequest) -> str:
        raise JudgeUnavailable("Judge disabled until isolation acceptance checks pass")
