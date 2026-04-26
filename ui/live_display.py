from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn

from core.models import Finding


console = Console()


def display_findings_table(findings: list[Finding]) -> Table:
    """Build a Rich table summarizing findings by category."""
    from collections import defaultdict

    categories = defaultdict(lambda: (0, 0))
    for f in findings:
        count, total = categories[f.category]
        categories[f.category] = (count + 1, total + f.size_bytes)

    table = Table(title="Reclaimable Space", border_style="blue")
    table.add_column("Category", style="cyan")
    table.add_column("Items", justify="right")
    table.add_column("Size", justify="right", style="green")
    table.add_column("Risk", justify="center")

    risk_colors = {"none": "green", "low": "blue", "medium": "yellow", "high": "red"}
    for cat, (count, size_bytes) in sorted(categories.items(), key=lambda x: -x[1][1]):
        risk = findings[[f.category for f in findings].index(cat)].risk
        color = risk_colors.get(risk, "white")
        size_str = _fmt_size(size_bytes)
        table.add_row(cat, str(count), size_str, f"[{color}]{risk}[/{color}]")

    total_bytes = sum(f.size_bytes for f in findings)
    table.add_section()
    table.add_row(
        "[bold]TOTAL[/bold]", str(len(findings)), f"[bold]{_fmt_size(total_bytes)}[/bold]", ""
    )
    return table


def _fmt_size(size_bytes: int) -> str:
    if size_bytes >= 1024**3:
        return f"{size_bytes / 1024**3:.1f} GB"
    if size_bytes >= 1024**2:
        return f"{size_bytes / 1024**2:.1f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes} B"


def run_scan_with_progress(
    detector_fns: list,
    root: Path,
) -> list[Finding]:
    """Run detectors with a live spinner and return all findings."""
    findings: list[Finding] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Scanning filesystem...", total=None)
        for detector_fn in detector_fns:
            for finding in detector_fn(root):
                findings.append(finding)
                progress.update(task, description=f"Found {len(findings)} items...")

    return findings
