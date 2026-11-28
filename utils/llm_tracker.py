"""LLM usage tracking with token counting and cost calculation."""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from contextlib import contextmanager
import pytz


class LLMUsageTracker:
    """Track LLM API usage for cost monitoring."""

    # Cost per 1K tokens (Claude Sonnet 4)
    COST_PER_1K_INPUT = 0.003
    COST_PER_1K_OUTPUT = 0.015

    def __init__(self, log_dir: Optional[Path] = None):
        """
        Initialize usage tracker.

        Args:
            log_dir: Directory for usage logs (defaults to ./logs/llm_usage)
        """
        self.log_dir = log_dir or Path(__file__).parent.parent / "logs" / "llm_usage"
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.timezone = pytz.timezone("Asia/Kolkata")
        self.current_session_id: Optional[str] = None
        self.session_start: Optional[datetime] = None

    def start_session(self, task_type: str) -> str:
        """
        Start a new tracking session.

        Args:
            task_type: Type of task (e.g., "market_regime", "entry_signals", "adjustments")

        Returns:
            Session ID
        """
        self.current_session_id = str(uuid.uuid4())[:8]
        self.session_start = datetime.now(self.timezone)

        return self.current_session_id

    def log_usage(
        self,
        task_type: str,
        agent_name: str,
        input_tokens: int,
        output_tokens: int,
        model: str = "claude-sonnet-4",
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log LLM API usage.

        Args:
            task_type: Type of task being performed
            agent_name: Name of the agent making the call
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: LLM model used
            metadata: Additional metadata
        """
        now = datetime.now(self.timezone)
        date_str = now.strftime("%Y-%m-%d")

        total_tokens = input_tokens + output_tokens
        cost = self._calculate_cost(input_tokens, output_tokens)

        usage_record = {
            "timestamp": now.isoformat(),
            "session_id": self.current_session_id or "unknown",
            "task_type": task_type,
            "agent_name": agent_name,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "cost_usd": round(cost, 6),
            "metadata": metadata or {}
        }

        # Append to daily log file
        daily_log_path = self.log_dir / f"{date_str}.json"
        self._append_to_daily_log(daily_log_path, usage_record)

        # Update rolling summary
        self._update_summary()

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost in USD."""
        input_cost = (input_tokens / 1000) * self.COST_PER_1K_INPUT
        output_cost = (output_tokens / 1000) * self.COST_PER_1K_OUTPUT
        return input_cost + output_cost

    def _append_to_daily_log(self, log_path: Path, record: Dict[str, Any]):
        """Append usage record to daily log file."""
        records = []

        # Read existing records if file exists
        if log_path.exists():
            with open(log_path, 'r') as f:
                try:
                    records = json.load(f)
                except json.JSONDecodeError:
                    records = []

        records.append(record)

        # Write back atomically
        with open(log_path, 'w') as f:
            json.dump(records, f, indent=2)

    def _update_summary(self):
        """Update 7-day rolling summary."""
        from datetime import timedelta

        now = datetime.now(self.timezone)
        summary_data = {
            "last_updated": now.isoformat(),
            "summary_period": {
                "start_date": (now - timedelta(days=6)).strftime("%Y-%m-%d"),
                "end_date": now.strftime("%Y-%m-%d"),
                "days": 7
            },
            "totals": {
                "sessions": 0,
                "total_tokens": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_cost_usd": 0.0
            },
            "by_task_type": {},
            "by_agent": {},
            "daily_breakdown": []
        }

        # Collect data from last 7 days
        for i in range(7):
            check_date = now - timedelta(days=i)
            date_str = check_date.strftime("%Y-%m-%d")
            daily_log_path = self.log_dir / f"{date_str}.json"

            if not daily_log_path.exists():
                continue

            with open(daily_log_path, 'r') as f:
                try:
                    records = json.load(f)
                except json.JSONDecodeError:
                    continue

            # Aggregate daily data
            day_totals = {
                "date": date_str,
                "sessions": len(set(r["session_id"] for r in records)),
                "total_tokens": sum(r["total_tokens"] for r in records),
                "total_cost_usd": sum(r["cost_usd"] for r in records)
            }
            summary_data["daily_breakdown"].append(day_totals)

            # Aggregate by task type
            for record in records:
                task_type = record["task_type"]
                if task_type not in summary_data["by_task_type"]:
                    summary_data["by_task_type"][task_type] = {
                        "calls": 0,
                        "total_tokens": 0,
                        "total_cost_usd": 0.0
                    }

                summary_data["by_task_type"][task_type]["calls"] += 1
                summary_data["by_task_type"][task_type]["total_tokens"] += record["total_tokens"]
                summary_data["by_task_type"][task_type]["total_cost_usd"] += record["cost_usd"]

            # Aggregate by agent
            for record in records:
                agent_name = record["agent_name"]
                if agent_name not in summary_data["by_agent"]:
                    summary_data["by_agent"][agent_name] = {
                        "calls": 0,
                        "total_tokens": 0,
                        "total_cost_usd": 0.0
                    }

                summary_data["by_agent"][agent_name]["calls"] += 1
                summary_data["by_agent"][agent_name]["total_tokens"] += record["total_tokens"]
                summary_data["by_agent"][agent_name]["total_cost_usd"] += record["cost_usd"]

            # Update totals
            summary_data["totals"]["sessions"] += day_totals["sessions"]
            summary_data["totals"]["total_tokens"] += day_totals["total_tokens"]
            summary_data["totals"]["total_cost_usd"] += day_totals["total_cost_usd"]

        # Round costs
        summary_data["totals"]["total_cost_usd"] = round(
            summary_data["totals"]["total_cost_usd"], 4
        )
        for task_data in summary_data["by_task_type"].values():
            task_data["total_cost_usd"] = round(task_data["total_cost_usd"], 4)
        for agent_data in summary_data["by_agent"].values():
            agent_data["total_cost_usd"] = round(agent_data["total_cost_usd"], 4)

        # Write summary file
        summary_path = self.log_dir / "usage_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(summary_data, f, indent=2)

    @contextmanager
    def track(self, task_type: str, agent_name: str):
        """
        Context manager for tracking LLM usage.

        Usage:
            with tracker.track("market_regime", "MarketResearchAgent") as session:
                response = llm_client.messages.create(...)
                session.log(response.usage.input_tokens, response.usage.output_tokens)
        """
        session_id = self.start_session(task_type)

        class Session:
            def __init__(self, tracker, task_type, agent_name):
                self.tracker = tracker
                self.task_type = task_type
                self.agent_name = agent_name

            def log(self, input_tokens: int, output_tokens: int, metadata: Optional[Dict] = None):
                self.tracker.log_usage(
                    self.task_type,
                    self.agent_name,
                    input_tokens,
                    output_tokens,
                    metadata=metadata
                )

        yield Session(self, task_type, agent_name)


# Global instance
_usage_tracker: Optional[LLMUsageTracker] = None


def get_usage_tracker() -> LLMUsageTracker:
    """Get global usage tracker instance."""
    global _usage_tracker
    if _usage_tracker is None:
        _usage_tracker = LLMUsageTracker()
    return _usage_tracker
