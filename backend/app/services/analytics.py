from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.db_models import (
    Commit,
    Issue,
    PullRequest,
    Repository,
    SyncStatus,
    WorkflowRun,
)


def resolve_date_range(
    preset: Optional[str],
    start_date: Optional[datetime],
    end_date: Optional[datetime],
) -> Tuple[Optional[datetime], Optional[datetime]]:
    now = datetime.now(timezone.utc)
    if preset == "7d":
        return now - timedelta(days=7), now
    if preset == "30d":
        return now - timedelta(days=30), now
    if preset == "90d":
        return now - timedelta(days=90), now
    if preset == "1y":
        return now - timedelta(days=365), now
    if preset == "custom":
        return start_date, end_date
    return None, None


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def compute_overview_metrics(
    db: Session,
    user_id: str,
    repo_id: Optional[str] = None,
    start_dt: Optional[datetime] = None,
    end_dt: Optional[datetime] = None,
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    repo_q = db.query(Repository).filter(Repository.user_id == user_id, Repository.is_accessible.is_(True))
    if repo_id:
        repo_q = repo_q.filter(Repository.id == repo_id)
    repos = repo_q.all()
    repo_ids = [r.id for r in repos]
    repo_map = {r.id: r for r in repos}

    sync_row = db.query(SyncStatus).filter(SyncStatus.user_id == user_id).first()
    historical_complete = bool(sync_row.historical_complete) if sync_row else False

    if not repo_ids:
        return {
            "total_repositories": 0,
            "total_commits": 0,
            "commits_this_week": 0,
            "commits_this_month": 0,
            "total_pull_requests": 0,
            "open_pull_requests": 0,
            "merged_pull_requests": 0,
            "open_issues": 0,
            "actions_success_rate": None,
            "recent_workflow_failures": [],
            "has_data": False,
            "historical_complete": historical_complete,
        }

    # Commits
    commit_q = db.query(Commit).filter(Commit.user_id == user_id, Commit.repository_id.in_(repo_ids))
    if start_dt:
        commit_q = commit_q.filter(Commit.author_date >= start_dt)
    if end_dt:
        commit_q = commit_q.filter(Commit.author_date <= end_dt)
    commits = commit_q.all()

    commits_week = sum(1 for c in commits if _ensure_utc(c.author_date) >= week_ago)
    commits_month = sum(1 for c in commits if _ensure_utc(c.author_date) >= month_ago)

    # Pull Requests
    pr_q = db.query(PullRequest).filter(PullRequest.user_id == user_id, PullRequest.repository_id.in_(repo_ids))
    if start_dt:
        pr_q = pr_q.filter(PullRequest.github_created_at >= start_dt)
    if end_dt:
        pr_q = pr_q.filter(PullRequest.github_created_at <= end_dt)
    prs = pr_q.all()

    open_prs = sum(1 for p in prs if p.state == "open")
    merged_prs = sum(1 for p in prs if p.is_merged)

    # Issues
    issue_q = db.query(Issue).filter(
        Issue.user_id == user_id, Issue.repository_id.in_(repo_ids), Issue.state == "open"
    )
    if start_dt:
        issue_q = issue_q.filter(Issue.github_created_at >= start_dt)
    if end_dt:
        issue_q = issue_q.filter(Issue.github_created_at <= end_dt)
    open_issues = issue_q.count()

    # Workflow Runs
    run_q = db.query(WorkflowRun).filter(WorkflowRun.user_id == user_id, WorkflowRun.repository_id.in_(repo_ids))
    if start_dt:
        run_q = run_q.filter(WorkflowRun.github_created_at >= start_dt)
    if end_dt:
        run_row_end = end_dt
        run_q = run_q.filter(WorkflowRun.github_created_at <= run_row_end)
    runs = run_q.order_by(WorkflowRun.github_created_at.desc()).all()

    completed_runs = [r for r in runs if r.conclusion in ("success", "failure", "timed_out")]
    success_rate: Optional[float] = None
    if completed_runs:
        successes = sum(1 for r in completed_runs if r.conclusion == "success")
        success_rate = round((successes / len(completed_runs)) * 100.0, 1)

    failures = [
        {
            "id": r.id,
            "workflow_name": r.workflow_name,
            "run_number": r.run_number,
            "repository_name": repo_map[r.repository_id].name if r.repository_id in repo_map else "",
            "repository_full_name": repo_map[r.repository_id].full_name if r.repository_id in repo_map else "",
            "branch": r.branch,
            "conclusion": r.conclusion,
            "html_url": r.html_url,
            "github_created_at": r.github_created_at.isoformat(),
        }
        for r in runs
        if r.conclusion == "failure"
    ][:5]

    return {
        "total_repositories": len(repos),
        "total_commits": len(commits),
        "commits_this_week": commits_week,
        "commits_this_month": commits_month,
        "total_pull_requests": len(prs),
        "open_pull_requests": open_prs,
        "merged_pull_requests": merged_prs,
        "open_issues": open_issues,
        "actions_success_rate": success_rate,
        "recent_workflow_failures": failures,
        "has_data": True,
        "historical_complete": historical_complete,
    }


def compute_analytics(
    db: Session,
    user_id: str,
    repo_id: Optional[str] = None,
    start_dt: Optional[datetime] = None,
    end_dt: Optional[datetime] = None,
) -> Dict[str, Any]:
    repo_q = db.query(Repository).filter(Repository.user_id == user_id, Repository.is_accessible.is_(True))
    if repo_id:
        repo_q = repo_q.filter(Repository.id == repo_id)
    repos = repo_q.all()
    repo_ids = [r.id for r in repos]
    repo_map = {r.id: r for r in repos}

    sync_row = db.query(SyncStatus).filter(SyncStatus.user_id == user_id).first()
    historical_complete = bool(sync_row.historical_complete) if sync_row else False

    if not repo_ids:
        return {
            "has_data": False,
            "historical_complete": historical_complete,
            "daily_commits": [],
            "weekly_commits": [],
            "monthly_commits": [],
            "most_active_repositories": [],
            "most_active_contributors": [],
            "commits_by_weekday": [],
            "commits_by_hour": [],
            "language_distribution": [],
            "pr_merge_rate": None,
            "avg_pr_merge_hours": None,
            "actions_breakdown": {"success": 0, "failure": 0, "cancelled": 0, "other": 0, "success_rate": None},
            "contribution_heatmap": [],
        }

    commit_q = db.query(Commit).filter(Commit.user_id == user_id, Commit.repository_id.in_(repo_ids))
    if start_dt:
        commit_q = commit_q.filter(Commit.author_date >= start_dt)
    if end_dt:
        commit_q = commit_q.filter(Commit.author_date <= end_dt)
    commits = commit_q.all()

    daily_counts: Dict[str, int] = defaultdict(int)
    weekly_counts: Dict[str, int] = defaultdict(int)
    monthly_counts: Dict[str, int] = defaultdict(int)
    repo_commit_counts: Counter = Counter()
    contributor_counts: Counter = Counter()
    weekday_counts = [0] * 7  # Mon=0..Sun=6
    hour_counts = [0] * 24

    for c in commits:
        dt = _ensure_utc(c.author_date)
        daily_counts[dt.strftime("%Y-%m-%d")] += 1
        iso_year, iso_week, _ = dt.isocalendar()
        weekly_counts[f"{iso_year}-W{iso_week:02d}"] += 1
        monthly_counts[dt.strftime("%Y-%m")] += 1
        repo_commit_counts[c.repository_id] += 1
        contributor_key = c.author_github_username or c.author_name
        contributor_counts[contributor_key] += 1
        weekday_counts[dt.weekday()] += 1
        hour_counts[dt.hour] += 1

    daily_series = [{"date": k, "count": v} for k, v in sorted(daily_counts.items())[-30:]]
    weekly_series = [{"week": k, "count": v} for k, v in sorted(weekly_counts.items())[-12:]]
    monthly_series = [{"month": k, "count": v} for k, v in sorted(monthly_counts.items())[-12:]]

    most_active_repos = [
        {
            "repository_id": rid,
            "name": repo_map[rid].name,
            "full_name": repo_map[rid].full_name,
            "commits": count,
        }
        for rid, count in repo_commit_counts.most_common(10)
        if rid in repo_map
    ]

    most_active_contributors = [
        {"contributor": name, "commits": count}
        for name, count in contributor_counts.most_common(10)
    ]

    weekday_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    commits_by_weekday = [{"day": weekday_names[i], "count": weekday_counts[i]} for i in range(7)]
    commits_by_hour = [{"hour": f"{h:02d}:00", "count": hour_counts[h]} for h in range(24)]

    # Language distribution across accessible repos
    lang_bytes: Counter = Counter()
    for r in repos:
        if r.languages_breakdown:
            for lang, b in r.languages_breakdown.items():
                lang_bytes[lang] += int(b)
        elif r.language:
            lang_bytes[r.language] += 1
    total_lang_bytes = sum(lang_bytes.values())
    language_distribution = [
        {
            "language": lang,
            "bytes": val,
            "percentage": round((val / total_lang_bytes) * 100.0, 1) if total_lang_bytes else 0.0,
        }
        for lang, val in lang_bytes.most_common(8)
    ]

    # PR merge rate & average merge time
    pr_q = db.query(PullRequest).filter(PullRequest.user_id == user_id, PullRequest.repository_id.in_(repo_ids))
    if start_dt:
        pr_q = pr_q.filter(PullRequest.github_created_at >= start_dt)
    if end_dt:
        pr_q = pr_q.filter(PullRequest.github_created_at <= end_dt)
    prs = pr_q.all()

    closed_or_merged = [p for p in prs if p.state == "closed" or p.is_merged]
    merged_prs = [p for p in prs if p.is_merged and p.merged_at]
    pr_merge_rate = round((len(merged_prs) / len(closed_or_merged)) * 100.0, 1) if closed_or_merged else None

    merge_durations = [
        (_ensure_utc(p.merged_at) - _ensure_utc(p.github_created_at)).total_seconds() / 3600.0
        for p in merged_prs
        if p.merged_at and _ensure_utc(p.merged_at) >= _ensure_utc(p.github_created_at)
    ]
    avg_pr_merge_hours = round(sum(merge_durations) / len(merge_durations), 1) if merge_durations else None

    # Actions breakdown
    run_q = db.query(WorkflowRun).filter(WorkflowRun.user_id == user_id, WorkflowRun.repository_id.in_(repo_ids))
    if start_dt:
        run_q = run_q.filter(WorkflowRun.github_created_at >= start_dt)
    if end_dt:
        run_q = run_q.filter(WorkflowRun.github_created_at <= end_dt)
    runs = run_q.all()

    success_cnt = sum(1 for r in runs if r.conclusion == "success")
    failure_cnt = sum(1 for r in runs if r.conclusion == "failure")
    cancelled_cnt = sum(1 for r in runs if r.conclusion == "cancelled")
    other_cnt = len(runs) - (success_cnt + failure_cnt + cancelled_cnt)
    denom = success_cnt + failure_cnt
    actions_success_rate = round((success_cnt / denom) * 100.0, 1) if denom else None

    heatmap = [{"date": k, "count": v} for k, v in sorted(daily_counts.items())[-365:]]

    return {
        "has_data": True,
        "historical_complete": historical_complete,
        "daily_commits": daily_series,
        "weekly_commits": weekly_series,
        "monthly_commits": monthly_series,
        "most_active_repositories": most_active_repos,
        "most_active_contributors": most_active_contributors,
        "commits_by_weekday": commits_by_weekday,
        "commits_by_hour": commits_by_hour,
        "language_distribution": language_distribution,
        "pr_merge_rate": pr_merge_rate,
        "avg_pr_merge_hours": avg_pr_merge_hours,
        "actions_breakdown": {
            "success": success_cnt,
            "failure": failure_cnt,
            "cancelled": cancelled_cnt,
            "other": other_cnt,
            "success_rate": actions_success_rate,
        },
        "contribution_heatmap": heatmap,
    }
