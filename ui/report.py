from rich.console import Console
from rich.panel import Panel

from core.models import ExecutionReport


console = Console()


def print_completion_report(
    report: ExecutionReport,
    before_free_bytes: int,
    after_free_bytes: int,
) -> None:
    """Print the final before/after report."""

    def fmt(b: int) -> str:
        return f"{b / 1024**3:.1f} GB"

    panel_content = (
        f"[bold green]✅ Cleanup Complete![/bold green]\n\n"
        f"📉 Before:  {fmt(before_free_bytes)} free\n"
        f"📈 After:   {fmt(after_free_bytes)} free\n"
        f"🎯 Freed:   {fmt(report.bytes_reclaimed)} recovered\n\n"
        f"Files deleted:    {report.deleted_count:>6}\n"
        f"Files archived:   {report.archived_count:>6}\n"
        f"Files truncated:  {report.truncated_count:>6}\n"
        f"Files skipped:    {report.skipped_count:>6}\n"
        f"Time elapsed:     {report.elapsed_seconds:.1f}s\n"
    )
    if report.errors:
        panel_content += f"\n[red]{len(report.errors)} errors (see log)[/red]"

    console.print(Panel(panel_content, title="Digital Spring Clean", border_style="green"))
