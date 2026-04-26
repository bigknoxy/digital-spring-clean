from pathlib import Path
from dataclasses import dataclass, field

try:
    import tomllib
except Exception:
    import tomli as tomllib


@dataclass
class ScanConfig:
    paths: list[str] = field(default_factory=lambda: ["~/"])
    exclude: list[str] = field(
        default_factory=lambda: [
            "~/Documents/**",
            "~/Pictures/**",
            "~/Music/**",
            "~/Movies/**",
            "~/Desktop/**",
        ]
    )
    max_scan_depth: int = 10


@dataclass
class PolicyConfig:
    allow_delete_orphan_node_modules: bool = True
    allow_delete_pycache: bool = True
    allow_empty_trash: bool = True
    allow_docker_cleanup: bool = True
    downloads_age_days: int = 30
    log_truncate_bytes: int = 1_000_000
    min_file_size_bytes: int = 102_400
    min_duplicate_size_bytes: int = 1024
    allow_aggressive: bool = False


@dataclass
class ArchiveConfig:
    enabled: bool = True
    archive_dir: str = "~/SpringCleanArchives"
    compression: str = "zip"


@dataclass
class AppConfig:
    scan: ScanConfig = field(default_factory=ScanConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    archive: ArchiveConfig = field(default_factory=ArchiveConfig)

    @classmethod
    def from_toml(cls, path: Path = Path("config.toml")) -> "AppConfig":
        if not path.exists():
            return cls()
        with open(path, "rb") as f:
            data = tomllib.load(f)
        cfg = cls()
        if "scan" in data:
            for k, v in data["scan"].items():
                if hasattr(cfg.scan, k):
                    setattr(cfg.scan, k, v)
        if "policy" in data:
            for k, v in data["policy"].items():
                if hasattr(cfg.policy, k):
                    setattr(cfg.policy, k, v)
        if "archive" in data:
            for k, v in data["archive"].items():
                if hasattr(cfg.archive, k):
                    setattr(cfg.archive, k, v)
        return cfg
