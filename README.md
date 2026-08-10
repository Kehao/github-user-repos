# github-user-repos MCP

一个极简的 GitHub MCP 服务器：**只提供一个工具** —— 通过用户名列出该用户的 GitHub 公开项目列表。

基于官方 [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)（FastMCP），stdio 传输。

## 功能

| 工具 | 参数 | 说明 |
|---|---|---|
| `list_user_repos` | `username: string` | 列出指定 GitHub 用户的公开仓库（原创 + Fork 分组，按 Star 排序） |

- 分页拉取全量数据（per_page=100，最多 3 页）
- 用户不存在（404）、触发限速（403）均有明确中文错误提示
- 输出 Markdown 表格：名称、描述、语言、Stars、Forks、最近更新、链接

## 快速开始

### 1. 克隆并安装依赖

```bash
git clone https://github.com/Kehao/github-user-repos.git
cd github-user-repos
pip install -r requirements.txt
```

建议使用虚拟环境：`python -m venv .venv && source .venv/bin/activate`

### 2. 配置 MCP 服务器

在 WorkBuddy 的 `~/.workbuddy/mcp.json`（或你所用 MCP 客户端的配置）中注册：

```jsonc
{
  "mcpServers": {
    "github-user-repos": {
      "command": "/path/to/your/python",            // 指向安装了依赖的 python（建议用 venv 的绝对路径）
      "args": ["/path/to/github-user-repos/server.py"]
    }
  }
}
```

> WorkBuddy 用户：在连接器管理页 → 自定义连接 → 对 `github-user-repos` 点击「信任」即可启用。

### 3. 使用

在对话中自然语言调用即可：

> "用 github-user-repos 列出 facebook 的项目"

## 可选配置：GitHub Token

匿名调用 GitHub API 限速 60 次/小时；配置 Token 后可提升至 5000 次/小时：

```jsonc
{
  "mcpServers": {
    "github-user-repos": {
      "command": "/path/to/your/python",
      "args": ["/path/to/github-user-repos/server.py"],
      "env": { "GITHUB_TOKEN": "ghp_你的_token" }
    }
  }
}
```

## 目录结构

```
github-user-repos/
├── server.py          # MCP 服务器主程序（唯一入口）
├── requirements.txt   # Python 依赖
└── README.md
```

## 实现要点

- 数据源：`GET https://api.github.com/users/{username}/repos`（官方 REST API）
- 先校验用户存在（`/users/{username}`），再分页拉取仓库列表
- 输出按原创 / Fork 分组，组内按 Star 降序排列

## License

MIT
