import time
from pathlib import Path

import click
import psutil

from core.config import AppConfig
from core.models import ExecutionReport
from core.undo_log import UNDO_LOG_PATH, read_undo_records
from ui.live_display import display_findings_table, console
from ui.report import print_completion_report


@click.group()
def cli():
    """🧹 Digital Spring Clean — Reclaim your disk space."""
    pass


@cli.command()
@click.option("--confirm", is_flag=True, help="Actually execute cleanup (default: dry-run)")
@click.option("--safe-only", is_flag=True, help="Only Tier 1 zero-risk items")
@click.option("--aggressive", is_flag=True, help="Include Tier 3 high-risk items")
@click.option("--config", "cfg_path", default="config.toml", help="Path to config.toml")
def scan(confirm: bool, safe_only: bool, aggressive: bool, cfg_path: str):
    """Scan filesystem and show reclaimable space (dry-run by default)."""
    from core.detectors.cache_detector import detect_caches
    from core.detectors.log_detector import detect_large_logs
    from core.detectors.download_detector import detect_old_downloads
    from core.actions.delete import safe_delete
    from core.actions.truncate import safe_truncate
    from core.actions.archive import safe_archive
    from core.safety import apply_policy

    cfg = AppConfig.from_toml(Path(cfg_path))
    if aggressive:
        cfg.policy.allow_aggressive = True

    dry_run = not confirm
    if dry_run:
        console.print(
            "[yellow]DRY RUN MODE — no files will be touched. Pass --confirm to execute.[/yellow]"
        )

    before_disk = psutil.disk_usage(str(Path.home())).free

    # Collect findings from all detectors
    all_findings = []
    for raw_path in cfg.scan.paths:
        root = Path(raw_path).expanduser()
        if not root.exists():
            console.print(f"[yellow]Warning: {root} does not exist, skipping[/yellow]")
            continue
        console.print(f"Scanning [cyan]{root}[/cyan]...")

        # Cache detector
        for f in detect_caches(root, cfg.policy):
            all_findings.append(f)

        # Log detector
        for f in detect_large_logs(root, min_size=cfg.policy.log_truncate_bytes * 10):
            all_findings.append(f)

        # Download detector
        downloads_dir = root / "Downloads"
        for f in detect_old_downloads(downloads_dir, cfg.policy.downloads_age_days):
            all_findings.append(f)

    if not all_findings:
        console.print("[green]Nothing reclaimable found![/green]")
        return

    console.print(display_findings_table(all_findings))

    # Apply safety policy
    plan = apply_policy(all_findings, cfg.policy, cfg.scan.exclude)
    active = [e for e in plan.entries if e.action != "skip"]

    if not active:
        console.print("[yellow]All findings skipped by policy.[/yellow]")
        return

    total_bytes = sum(e.finding.size_bytes for e in active)
    plan_msg = f"Plan: {len(active)} actions"
    size_msg = f"~{total_bytes / 1024**3:.2f} GB to reclaim"
    console.print(f"\n[bold]{plan_msg} | {size_msg}[/bold]")

    if not confirm:
        console.print("\n[dim]Run with --confirm to execute this cleanup.[/dim]")
        return

    # Execute plan
    report = ExecutionReport()
    start = time.time()

    for entry in active:
        ok = False
        if entry.action == "delete":
            ok = safe_delete(entry.finding, UNDO_LOG_PATH, dry_run=False)
            if ok:
                report.deleted_count += 1
                report.bytes_reclaimed += entry.finding.size_bytes
        elif entry.action == "truncate":
            keep = cfg.policy.log_truncate_bytes
            ok = safe_truncate(entry.finding, UNDO_LOG_PATH, keep, dry_run=False)
            if ok:
                report.truncated_count += 1
                report.bytes_reclaimed += max(
                    0, entry.finding.size_bytes - cfg.policy.log_truncate_bytes
                )
        elif entry.action in ("archive", "link"):
            archive_dir = Path(cfg.archive.archive_dir).expanduser()
            ok = safe_archive(entry.finding, UNDO_LOG_PATH, archive_dir, dry_run=False)
            if ok:
                report.archived_count += 1
                report.bytes_reclaimed += entry.finding.size_bytes
        if not ok:
            report.errors.append(str(entry.finding.path))

    report.elapsed_seconds = time.time() - start
    after_disk = psutil.disk_usage(str(Path.home())).free
    print_completion_report(report, before_disk, after_disk)


@cli.command()
@click.option("--latest", default=1, help="Undo the last N actions")
@click.option("--log", "log_path", default=str(UNDO_LOG_PATH), help="Undo log path")
def undo(latest: int, log_path: str):
    """Undo the last N cleanup actions."""
    records = read_undo_records(Path(log_path), last_n=latest)
    if not records:
        console.print("[yellow]No undo records found.[/yellow]")
        return

    for record in reversed(records):
        console.print(f"Undoing {record.action} on {record.paths[0]}...")
        if record.action == "delete" and not record.backup_path:
            console.print("  [red]Cannot undo delete — no backup exists for this record[/red]")
        elif record.action in ("move", "truncate") and record.backup_path:
            backup = Path(record.backup_path)
            original = Path(record.paths[0])
            if backup.exists():
                import shutil

                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(backup), str(original))
                console.print(f"  [green]Restored {original}[/green]")
            else:
                console.print(f"  [red]Backup not found: {backup}[/red]")


@cli.command("config")
@click.option("--init", is_flag=True, help="Generate a default config.toml")
def config_cmd(init: bool):
    """Configuration management."""
    if init:
        default_cfg = Path(__file__).parent.parent / "config.toml"
        dest = Path("config.toml")
        if dest.exists():
            console.print("[yellow]config.toml already exists. Not overwriting.[/yellow]")
        else:
            import shutil

            shutil.copy(default_cfg, dest)
            console.print("[green]Created config.toml with defaults.[/green]")


@cli.command()
def health():
    """Show last cleanup summary."""
    records = read_undo_records()
    if not records:
        console.print("No cleanup history found. Run: clean scan")
        return
    total_size = sum(r.size_bytes for r in records)
    console.print("[bold]Digital Spring Clean — History[/bold]")
    console.print(f"  Total actions logged: {len(records)}")
    console.print(f"  Total space reclaimed: {total_size / 1024**3:.2f} GB")
    console.print(f"  Last action: {records[-1].timestamp[:10]}")


if __name__ == "__main__":
    cli()
