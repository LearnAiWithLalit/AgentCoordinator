"""Report generation for usage analysis."""

from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path

from .storage import UsageStorage
from .pricing import format_cost


class ReportGenerator:
    """Generate usage reports in various formats."""

    def __init__(self, storage: Optional[UsageStorage] = None):
        """Initialize report generator.

        Args:
            storage: Optional storage backend
        """
        self.storage = storage or UsageStorage()

    async def generate_daily_report(
        self,
        day: Optional[date] = None,
        format: str = "text",
    ) -> str:
        """Generate daily usage report.

        Args:
            day: Date to report on (default: today)
            format: Output format ("text", "json", "markdown")

        Returns:
            Report string
        """
        if day is None:
            day = date.today()

        # Get data from storage
        summary = await self.storage.get_date_range_summary(day, day)

        if format == "json":
            import json
            return json.dumps(summary, indent=2, default=str)

        if format == "markdown":
            return self._format_daily_markdown(day, summary)

        # Default: text format
        return self._format_daily_text(day, summary)

    async def generate_weekly_report(
        self,
        end_date: Optional[date] = None,
        format: str = "text",
    ) -> str:
        """Generate weekly usage report.

        Args:
            end_date: End date (default: today)
            format: Output format ("text", "json", "markdown")

        Returns:
            Report string
        """
        if end_date is None:
            end_date = date.today()

        start_date = end_date - timedelta(days=6)

        # Get data
        summary = await self.storage.get_date_range_summary(start_date, end_date)

        if format == "json":
            import json
            return json.dumps(summary, indent=2, default=str)

        if format == "markdown":
            return self._format_weekly_markdown(start_date, end_date, summary)

        return self._format_weekly_text(start_date, end_date, summary)

    async def generate_monthly_report(
        self,
        month: Optional[date] = None,
        format: str = "text",
    ) -> str:
        """Generate monthly usage report.

        Args:
            month: Month to report on (default: current month)
            format: Output format ("text", "json", "markdown")

        Returns:
            Report string
        """
        if month is None:
            month = date.today()

        # Get first and last day of month
        start_date = month.replace(day=1)
        if month.month == 12:
            end_date = date(month.year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(month.year, month.month + 1, 1) - timedelta(days=1)

        # Get data
        summary = await self.storage.get_date_range_summary(start_date, end_date)

        if format == "json":
            import json
            return json.dumps(summary, indent=2, default=str)

        if format == "markdown":
            return self._format_monthly_markdown(month, summary)

        return self._format_monthly_text(month, summary)

    async def export_to_csv(
        self,
        start_date: date,
        end_date: date,
        output_path: Path,
    ) -> None:
        """Export usage data to CSV.

        Args:
            start_date: Start date
            end_date: End date
            output_path: Output file path
        """
        import csv

        logs = []
        current = start_date
        while current <= end_date:
            day_logs = await self.storage.get_daily_usage(current)
            logs.extend(day_logs)
            current += timedelta(days=1)

        with open(output_path, "w", newline="") as f:
            if not logs:
                return

            writer = csv.DictWriter(f, fieldnames=[
                "timestamp",
                "provider",
                "agent",
                "model",
                "input_tokens",
                "output_tokens",
                "cost",
                "session_id",
            ])

            writer.writeheader()

            for log in logs:
                writer.writerow({
                    "timestamp": log.timestamp.isoformat(),
                    "provider": log.provider,
                    "agent": log.agent,
                    "model": log.model,
                    "input_tokens": log.input_tokens,
                    "output_tokens": log.output_tokens,
                    "cost": log.cost,
                    "session_id": log.session_id,
                })

    def _format_daily_text(self, day: date, summary: Dict[str, Any]) -> str:
        """Format daily report as text."""
        lines = []
        lines.append("=" * 60)
        lines.append(f"Daily Usage Report - {day.strftime('%Y-%m-%d')}")
        lines.append("=" * 60)
        lines.append("")

        # Totals
        lines.append(f"Total Cost: {format_cost(summary['total_cost'])}")
        lines.append(f"Total Tokens: {summary['total_tokens']:,}")
        lines.append(f"Total Requests: {summary['total_requests']}")
        lines.append("")

        # By Provider
        if summary['by_provider']:
            lines.append("By Provider:")
            for provider, stats in summary['by_provider'].items():
                lines.append(
                    f"  {provider.capitalize():12} {format_cost(stats['total_cost']):>10} "
                    f"({stats['total_tokens']:>8,} tokens, {stats['request_count']:>4} requests)"
                )
            lines.append("")

        # By Agent
        if summary['by_agent']:
            lines.append("By Agent:")
            for agent, stats in summary['by_agent'].items():
                lines.append(
                    f"  {agent.capitalize():12} {format_cost(stats['total_cost']):>10} "
                    f"({stats['total_tokens']:>8,} tokens, {stats['request_count']:>4} requests)"
                )
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def _format_daily_markdown(self, day: date, summary: Dict[str, Any]) -> str:
        """Format daily report as markdown."""
        lines = []
        lines.append(f"# Daily Usage Report - {day.strftime('%Y-%m-%d')}")
        lines.append("")

        # Totals
        lines.append("## Summary")
        lines.append("")
        lines.append(f"- **Total Cost:** {format_cost(summary['total_cost'])}")
        lines.append(f"- **Total Tokens:** {summary['total_tokens']:,}")
        lines.append(f"- **Total Requests:** {summary['total_requests']}")
        lines.append("")

        # By Provider
        if summary['by_provider']:
            lines.append("## By Provider")
            lines.append("")
            lines.append("| Provider | Cost | Tokens | Requests |")
            lines.append("|----------|------|--------|----------|")
            for provider, stats in summary['by_provider'].items():
                lines.append(
                    f"| {provider.capitalize()} | {format_cost(stats['total_cost'])} | "
                    f"{stats['total_tokens']:,} | {stats['request_count']} |"
                )
            lines.append("")

        # By Agent
        if summary['by_agent']:
            lines.append("## By Agent")
            lines.append("")
            lines.append("| Agent | Cost | Tokens | Requests |")
            lines.append("|-------|------|--------|----------|")
            for agent, stats in summary['by_agent'].items():
                lines.append(
                    f"| {agent.capitalize()} | {format_cost(stats['total_cost'])} | "
                    f"{stats['total_tokens']:,} | {stats['request_count']} |"
                )
            lines.append("")

        return "\n".join(lines)

    def _format_weekly_text(
        self,
        start_date: date,
        end_date: date,
        summary: Dict[str, Any],
    ) -> str:
        """Format weekly report as text."""
        lines = []
        lines.append("=" * 60)
        lines.append(
            f"Weekly Usage Report - {start_date.strftime('%Y-%m-%d')} "
            f"to {end_date.strftime('%Y-%m-%d')}"
        )
        lines.append("=" * 60)
        lines.append("")

        # Totals
        lines.append(f"Total Cost: {format_cost(summary['total_cost'])}")
        lines.append(f"Total Tokens: {summary['total_tokens']:,}")
        lines.append(f"Total Requests: {summary['total_requests']}")
        lines.append("")

        # Daily average
        days = (end_date - start_date).days + 1
        avg_cost = summary['total_cost'] / days
        avg_tokens = summary['total_tokens'] / days
        lines.append(f"Daily Average Cost: {format_cost(avg_cost)}")
        lines.append(f"Daily Average Tokens: {avg_tokens:,.0f}")
        lines.append("")

        # By Provider
        if summary['by_provider']:
            lines.append("By Provider:")
            for provider, stats in summary['by_provider'].items():
                lines.append(
                    f"  {provider.capitalize():12} {format_cost(stats['total_cost']):>10} "
                    f"({stats['total_tokens']:>8,} tokens)"
                )
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def _format_weekly_markdown(
        self,
        start_date: date,
        end_date: date,
        summary: Dict[str, Any],
    ) -> str:
        """Format weekly report as markdown."""
        lines = []
        lines.append(
            f"# Weekly Usage Report - {start_date.strftime('%Y-%m-%d')} "
            f"to {end_date.strftime('%Y-%m-%d')}"
        )
        lines.append("")

        # Totals
        lines.append("## Summary")
        lines.append("")
        lines.append(f"- **Total Cost:** {format_cost(summary['total_cost'])}")
        lines.append(f"- **Total Tokens:** {summary['total_tokens']:,}")
        lines.append(f"- **Total Requests:** {summary['total_requests']}")
        lines.append("")

        # Daily average
        days = (end_date - start_date).days + 1
        avg_cost = summary['total_cost'] / days
        avg_tokens = summary['total_tokens'] / days
        lines.append(f"- **Daily Average Cost:** {format_cost(avg_cost)}")
        lines.append(f"- **Daily Average Tokens:** {avg_tokens:,.0f}")
        lines.append("")

        return "\n".join(lines)

    def _format_monthly_text(self, month: date, summary: Dict[str, Any]) -> str:
        """Format monthly report as text."""
        lines = []
        lines.append("=" * 60)
        lines.append(f"Monthly Usage Report - {month.strftime('%B %Y')}")
        lines.append("=" * 60)
        lines.append("")

        # Totals
        lines.append(f"Total Cost: {format_cost(summary['total_cost'])}")
        lines.append(f"Total Tokens: {summary['total_tokens']:,}")
        lines.append(f"Total Requests: {summary['total_requests']}")
        lines.append("")

        # By Provider (with percentages)
        if summary['by_provider']:
            lines.append("By Provider:")
            total_cost = summary['total_cost']
            for provider, stats in summary['by_provider'].items():
                percent = (stats['total_cost'] / total_cost * 100) if total_cost > 0 else 0
                lines.append(
                    f"  {provider.capitalize():12} {format_cost(stats['total_cost']):>10} "
                    f"({percent:>5.1f}% of total)"
                )
            lines.append("")

        # By Agent (with percentages)
        if summary['by_agent']:
            lines.append("By Agent:")
            total_cost = summary['total_cost']
            for agent, stats in summary['by_agent'].items():
                percent = (stats['total_cost'] / total_cost * 100) if total_cost > 0 else 0
                lines.append(
                    f"  {agent.capitalize():12} {format_cost(stats['total_cost']):>10} "
                    f"({percent:>5.1f}% of total)"
                )
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def _format_monthly_markdown(self, month: date, summary: Dict[str, Any]) -> str:
        """Format monthly report as markdown."""
        lines = []
        lines.append(f"# Monthly Usage Report - {month.strftime('%B %Y')}")
        lines.append("")

        # Totals
        lines.append("## Summary")
        lines.append("")
        lines.append(f"- **Total Cost:** {format_cost(summary['total_cost'])}")
        lines.append(f"- **Total Tokens:** {summary['total_tokens']:,}")
        lines.append(f"- **Total Requests:** {summary['total_requests']}")
        lines.append("")

        # By Provider
        if summary['by_provider']:
            lines.append("## By Provider")
            lines.append("")
            lines.append("| Provider | Cost | Percentage | Tokens | Requests |")
            lines.append("|----------|------|------------|--------|----------|")
            total_cost = summary['total_cost']
            for provider, stats in summary['by_provider'].items():
                percent = (stats['total_cost'] / total_cost * 100) if total_cost > 0 else 0
                lines.append(
                    f"| {provider.capitalize()} | {format_cost(stats['total_cost'])} | "
                    f"{percent:.1f}% | {stats['total_tokens']:,} | {stats['request_count']} |"
                )
            lines.append("")

        return "\n".join(lines)
