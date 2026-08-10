"""
极简 GitHub MCP 服务器 —— 只做一件事：
通过用户名列出该用户的 GitHub 公开项目（仓库）列表。

传输方式：stdio（MCP stdio transport）
工具：
  list_user_repos(username) -> 该用户的公开仓库列表

可选环境变量：
  GITHUB_TOKEN  GitHub Personal Access Token（可选，配置后提高 API 速率限制）
"""

from __future__ import annotations

import os

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE = "https://api.github.com"

mcp = FastMCP(
    "github-user-repos",
    instructions=(
        "该服务器仅提供 list_user_repos 一个工具，用于按用户名查询 GitHub 用户的公开项目列表。"
    ),
)


def _headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _fetch_user_repos(username: str) -> tuple[list[dict], dict]:
    """拉取用户全部公开仓库，返回 (仓库列表, 用户信息)。"""
    with httpx.Client(timeout=30) as client:
        # 1. 先确认用户存在，顺带拿到用户信息
        user_resp = client.get(f"{API_BASE}/users/{username}", headers=_headers())
        if user_resp.status_code == 404:
            raise ValueError(f"GitHub 用户不存在：{username}")
        if user_resp.status_code == 403:
            raise RuntimeError("GitHub API 速率限制已触发，请稍后重试或配置 GITHUB_TOKEN")
        user_resp.raise_for_status()
        user_info = user_resp.json()

        # 2. 分页拉取仓库（per_page 上限 100，最多取 3 页共 300 个）
        repos: list[dict] = []
        for page in range(1, 4):
            resp = client.get(
                f"{API_BASE}/users/{username}/repos",
                params={"per_page": 100, "page": page, "type": "all", "sort": "updated"},
                headers=_headers(),
            )
            if resp.status_code == 403:
                raise RuntimeError("GitHub API 速率限制已触发，请稍后重试或配置 GITHUB_TOKEN")
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            repos.extend(batch)

        return repos, user_info


@mcp.tool()
def list_user_repos(username: str) -> str:
    """列出指定 GitHub 用户（username）名下的公开项目/仓库列表。

    Args:
        username: GitHub 用户名（例如 "Kehao"、"facebook"）
    """
    try:
        repos, user_info = _fetch_user_repos(username)
    except ValueError as e:
        return f"错误：{e}"
    except httpx.HTTPStatusError as e:
        return f"错误：GitHub API 请求失败（HTTP {e.response.status_code}）"
    except RuntimeError as e:
        return f"错误：{e}"

    if not repos:
        return f"用户 {username} 没有公开仓库。"

    own = [r for r in repos if not r["fork"]]
    forked = [r for r in repos if r["fork"]]

    def _table(items: list[dict]) -> str:
        lines = ["| 项目 | 描述 | 语言 | Stars | Forks | 最近更新 |", "|---|---|---|---|---|---|"]
        for r in sorted(items, key=lambda x: -x["stargazers_count"]):
            desc = (r["description"] or "").replace("|", "/").replace("\n", " ").strip()
            lines.append(
                f"| [{r['name']}]({r['html_url']}) | {desc} | {r['language'] or '-'} | "
                f"{r['stargazers_count']} | {r['forks_count']} | {r['updated_at'][:10]} |"
            )
        return "\n".join(lines)

    name = user_info.get("name") or username
    bio = f"（{user_info['bio']}）" if user_info.get("bio") else ""
    parts = [
        f"# {username} 的 GitHub 项目列表",
        "",
        f"> 账号：[{username}]({user_info.get('html_url', f'https://github.com/{username}')})"
        f" | {name}{bio}",
        f"> 公开仓库共 {len(repos)} 个（原创 {len(own)}，Fork {len(forked)}）",
        "",
        f"## 原创项目（{len(own)}）",
        "",
        _table(own),
    ]
    if forked:
        parts += ["", f"## Fork 的项目（{len(forked)}）", "", _table(forked)]
    return "\n".join(parts)


if __name__ == "__main__":
    mcp.run(transport="stdio")
