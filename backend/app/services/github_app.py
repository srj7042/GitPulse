import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

import httpx
import jwt

from app.config import Settings

GITHUB_API_BASE = "https://api.github.com"
GITHUB_WEB_BASE = "https://github.com"


class GitHubAPIError(Exception):
    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.status_code = status_code


class GitHubInstallationRevokedError(GitHubAPIError):
    """Raised when a GitHub App installation has been uninstalled, suspended, or revoked."""


class GitHubAppClient:
    """Secure server-side GitHub App & REST API client."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._headers_base = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "GitPulse-Command-Center/1.0",
        }

    def build_oauth_authorize_url(self, state: str) -> str:
        params = urlencode(
            {
                "client_id": self.settings.github_client_id,
                "redirect_uri": f"{self.settings.backend_url}/api/auth/github/callback",
                "state": state,
            }
        )
        return f"{GITHUB_WEB_BASE}/login/oauth/authorize?{params}"

    def build_app_install_url(self, state: str) -> str:
        slug = self.settings.github_app_slug
        if slug:
            return f"{GITHUB_WEB_BASE}/apps/{slug}/installations/new?state={state}"
        return self.build_oauth_authorize_url(state)

    def create_app_jwt(self) -> str:
        private_key = self.settings.get_github_private_key()
        if not private_key or not self.settings.github_app_id:
            raise GitHubAPIError("GitHub App credentials are not configured", status_code=503)
        now = int(datetime.now(timezone.utc).timestamp())
        payload = {
            "iat": now - 60,
            "exp": now + (9 * 60),
            "iss": str(self.settings.github_app_id),
        }
        return jwt.encode(payload, private_key, algorithm="RS256")

    async def _request(
        self,
        method: str,
        url: str,
        token: str,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        retries: int = 2,
    ) -> Tuple[Any, httpx.Headers]:
        headers = {**self._headers_base, "Authorization": f"Bearer {token}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            for attempt in range(retries + 1):
                try:
                    resp = await client.request(method, url, headers=headers, params=params, json=json_body)
                except httpx.HTTPError as exc:
                    if attempt < retries:
                        await asyncio.sleep(1.5 * (attempt + 1))
                        continue
                    err_detail = str(exc) or type(exc).__name__
                    raise GitHubAPIError(
                        f"Network error contacting GitHub ({type(exc).__name__}): {err_detail}",
                        status_code=504,
                    )
                if resp.status_code in (401, 404) and "/app/installations/" in url:
                    raise GitHubInstallationRevokedError(
                        "GitHub App installation is no longer valid or was uninstalled.",
                        status_code=resp.status_code,
                    )
                if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
                    reset_ts = int(resp.headers.get("X-RateLimit-Reset", "0") or 0)
                    wait_sec = max(1, min(reset_ts - int(datetime.now(timezone.utc).timestamp()), 15))
                    if attempt < retries:
                        await asyncio.sleep(wait_sec)
                        continue
                    raise GitHubAPIError("GitHub API rate limit exceeded.", status_code=429)
                if resp.status_code == 429:
                    retry_after = int(resp.headers.get("Retry-After", "2") or 2)
                    if attempt < retries:
                        await asyncio.sleep(min(retry_after, 15))
                        continue
                    raise GitHubAPIError("GitHub API secondary rate limit exceeded.", status_code=429)
                if resp.status_code >= 400:
                    detail = resp.text[:300]
                    raise GitHubAPIError(f"GitHub API error ({resp.status_code}): {detail}", status_code=resp.status_code)
                if resp.status_code == 204 or not resp.content:
                    return None, resp.headers
                return resp.json(), resp.headers
        raise GitHubAPIError("GitHub API request failed after retries", status_code=502)

    async def exchange_code_for_user_token(self, code: str) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{GITHUB_WEB_BASE}/login/oauth/access_token",
                headers={"Accept": "application/json"},
                data={
                    "client_id": self.settings.github_client_id,
                    "client_secret": self.settings.github_client_secret,
                    "code": code,
                    "redirect_uri": f"{self.settings.backend_url}/api/auth/github/callback",
                },
            )
            if resp.status_code >= 400:
                raise GitHubAPIError("Failed to exchange OAuth code with GitHub", status_code=resp.status_code)
            data = resp.json()
            if "error" in data:
                raise GitHubAPIError(data.get("error_description") or data["error"], status_code=400)
            return data

    async def get_authenticated_user(self, user_token: str) -> Dict[str, Any]:
        data, _ = await self._request("GET", f"{GITHUB_API_BASE}/user", user_token)
        return data

    async def get_user_installations(self, user_token: str) -> List[Dict[str, Any]]:
        data, _ = await self._request("GET", f"{GITHUB_API_BASE}/user/installations", user_token, params={"per_page": 100})
        return data.get("installations", [])

    async def create_installation_access_token(self, installation_id: int) -> Tuple[str, datetime]:
        app_jwt = self.create_app_jwt()
        data, _ = await self._request(
            "POST",
            f"{GITHUB_API_BASE}/app/installations/{installation_id}/access_tokens",
            app_jwt,
        )
        expires_at = datetime.fromisoformat(data["expires_at"].replace("Z", "+00:00"))
        return data["token"], expires_at

    async def get_installation(self, installation_id: int) -> Dict[str, Any]:
        app_jwt = self.create_app_jwt()
        data, _ = await self._request(
            "GET",
            f"{GITHUB_API_BASE}/app/installations/{installation_id}",
            app_jwt,
        )
        return data

    async def list_installation_repositories(self, inst_token: str) -> List[Dict[str, Any]]:
        repos: List[Dict[str, Any]] = []
        page = 1
        while True:
            data, _ = await self._request(
                "GET",
                f"{GITHUB_API_BASE}/installation/repositories",
                inst_token,
                params={"per_page": 100, "page": page},
            )
            batch = data.get("repositories", [])
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return repos

    async def list_branches(self, inst_token: str, full_name: str) -> List[Dict[str, Any]]:
        branches: List[Dict[str, Any]] = []
        page = 1
        while page <= 5:
            data, _ = await self._request(
                "GET",
                f"{GITHUB_API_BASE}/repos/{full_name}/branches",
                inst_token,
                params={"per_page": 100, "page": page},
            )
            if not data:
                break
            branches.extend(data)
            if len(data) < 100:
                break
            page += 1
        return branches

    async def get_languages(self, inst_token: str, full_name: str) -> Dict[str, int]:
        data, _ = await self._request("GET", f"{GITHUB_API_BASE}/repos/{full_name}/languages", inst_token)
        return data or {}

    async def list_commits(
        self,
        inst_token: str,
        full_name: str,
        sha: Optional[str] = None,
        since: Optional[datetime] = None,
        max_pages: int = 10,
    ) -> List[Dict[str, Any]]:
        commits: List[Dict[str, Any]] = []
        page = 1
        while page <= max_pages:
            params: Dict[str, Any] = {"per_page": 100, "page": page}
            if sha:
                params["sha"] = sha
            if since:
                params["since"] = since.isoformat()
            try:
                data, _ = await self._request(
                    "GET",
                    f"{GITHUB_API_BASE}/repos/{full_name}/commits",
                    inst_token,
                    params=params,
                )
            except GitHubAPIError as exc:
                # Empty repository returns 409 Conflict ("Git Repository is empty.")
                if exc.status_code == 409:
                    return []
                raise
            if not data:
                break
            commits.extend(data)
            if len(data) < 100:
                break
            page += 1
        return commits

    async def get_commit_detail(self, inst_token: str, full_name: str, sha: str) -> Dict[str, Any]:
        data, _ = await self._request("GET", f"{GITHUB_API_BASE}/repos/{full_name}/commits/{sha}", inst_token)
        return data

    async def get_commit_associated_prs(self, inst_token: str, full_name: str, sha: str) -> List[Dict[str, Any]]:
        try:
            data, _ = await self._request(
                "GET",
                f"{GITHUB_API_BASE}/repos/{full_name}/commits/{sha}/pulls",
                inst_token,
            )
            return data or []
        except GitHubAPIError:
            return []

    async def list_pull_requests(
        self, inst_token: str, full_name: str, state: str = "all", max_pages: int = 5
    ) -> List[Dict[str, Any]]:
        prs: List[Dict[str, Any]] = []
        page = 1
        while page <= max_pages:
            data, _ = await self._request(
                "GET",
                f"{GITHUB_API_BASE}/repos/{full_name}/pulls",
                inst_token,
                params={"state": state, "sort": "updated", "direction": "desc", "per_page": 100, "page": page},
            )
            if not data:
                break
            prs.extend(data)
            if len(data) < 100:
                break
            page += 1
        return prs

    async def get_pull_request_detail(self, inst_token: str, full_name: str, number: int) -> Dict[str, Any]:
        data, _ = await self._request("GET", f"{GITHUB_API_BASE}/repos/{full_name}/pulls/{number}", inst_token)
        return data

    async def list_pull_request_reviews(self, inst_token: str, full_name: str, number: int) -> List[Dict[str, Any]]:
        data, _ = await self._request(
            "GET",
            f"{GITHUB_API_BASE}/repos/{full_name}/pulls/{number}/reviews",
            inst_token,
            params={"per_page": 100},
        )
        return data or []

    async def list_issues(
        self, inst_token: str, full_name: str, state: str = "all", max_pages: int = 5
    ) -> List[Dict[str, Any]]:
        issues: List[Dict[str, Any]] = []
        page = 1
        while page <= max_pages:
            data, _ = await self._request(
                "GET",
                f"{GITHUB_API_BASE}/repos/{full_name}/issues",
                inst_token,
                params={"state": state, "sort": "updated", "direction": "desc", "per_page": 100, "page": page},
            )
            if not data:
                break
            # GitHub's /issues endpoint includes PRs; filter them out
            issues.extend([item for item in data if "pull_request" not in item])
            if len(data) < 100:
                break
            page += 1
        return issues

    async def list_workflow_runs(self, inst_token: str, full_name: str, max_pages: int = 3) -> List[Dict[str, Any]]:
        runs: List[Dict[str, Any]] = []
        page = 1
        while page <= max_pages:
            data, _ = await self._request(
                "GET",
                f"{GITHUB_API_BASE}/repos/{full_name}/actions/runs",
                inst_token,
                params={"per_page": 50, "page": page},
            )
            batch = data.get("workflow_runs", [])
            runs.extend(batch)
            if len(batch) < 50:
                break
            page += 1
        return runs

    async def list_workflow_jobs(self, inst_token: str, full_name: str, run_id: int) -> List[Dict[str, Any]]:
        data, _ = await self._request(
            "GET",
            f"{GITHUB_API_BASE}/repos/{full_name}/actions/runs/{run_id}/jobs",
            inst_token,
            params={"per_page": 100},
        )
        return data.get("jobs", [])

    async def rerun_failed_jobs(self, inst_token: str, full_name: str, run_id: int) -> None:
        await self._request(
            "POST",
            f"{GITHUB_API_BASE}/repos/{full_name}/actions/runs/{run_id}/rerun-failed-jobs",
            inst_token,
        )

    async def list_releases(self, inst_token: str, full_name: str) -> List[Dict[str, Any]]:
        data, _ = await self._request(
            "GET",
            f"{GITHUB_API_BASE}/repos/{full_name}/releases",
            inst_token,
            params={"per_page": 50},
        )
        return data or []
