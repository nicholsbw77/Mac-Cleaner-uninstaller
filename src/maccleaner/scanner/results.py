from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class FoundFile:
    path: Path
    size: int
    confidence: str  # 'definite', 'probable', 'possible'
    is_symlink: bool = False

    @property
    def confidence_label(self) -> str:
        return self.confidence.capitalize()


@dataclass
class ScanResult:
    app_name: str
    bundle_id: Optional[str]
    definite: list[FoundFile] = field(default_factory=list)
    probable: list[FoundFile] = field(default_factory=list)
    possible: list[FoundFile] = field(default_factory=list)

    @property
    def all_files(self) -> list[FoundFile]:
        return self.definite + self.probable + self.possible

    @property
    def total_size(self) -> int:
        return sum(f.size for f in self.all_files)
