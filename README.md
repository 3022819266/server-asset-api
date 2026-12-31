# Server Asset API

一个基于 FastAPI 的服务器资产巡检服务，用于管理服务器资产、检查目标 IP 的 HTTP 响应状态，并保存巡检历史记录。

## 已实现功能

- 资产的新增、查询、更新和删除
- SQLite 数据持久化
- 数据库健康检查
- 异步 HTTP 巡检
- 巡检耗时和错误类型记录
- 巡检历史查询
- 删除资产时级联删除巡检记录
- 使用 pytest 进行自动化测试

## 技术栈

- Python 3.12
- FastAPI
- Pydantic v2
- uvicorn
- SQLite
- httpx2
- pytest

## 项目结构

```text
server_asset_api/
├─ app.py                  # 创建 FastAPI 应用、初始化数据库并注册路由
├─ db.py                   # SQLite 连接、建表和数据操作
├─ dependencies.py         # 数据库路径与请求级数据库连接依赖
├─ inspector.py            # 异步 HTTP 巡检与结果分类
├─ schemas.py              # Pydantic 请求和响应模型
├─ routers/
│  ├─ health.py            # 健康检查接口
│  ├─ assets.py            # 资产 CRUD 接口
│  └─ inspections.py       # 巡检与巡检历史接口
├─ services/
│  └─ inspections.py       # 巡检业务流程
├─ tests/
│  ├─ test_app.py          # API 集成测试
│  ├─ test_db.py           # 数据库层测试
│  └─ test_inspector.py    # 巡检器测试
└─ requirements.txt
```

## 快速开始

在项目根目录 `E:\server_asset_api` 中打开 PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

如果项目目录中已经存在 `.venv`，可以跳过创建虚拟环境的步骤。

服务启动后可访问：

- Swagger UI：<http://127.0.0.1:8000/docs>
- ReDoc：<http://127.0.0.1:8000/redoc>
- OpenAPI JSON：<http://127.0.0.1:8000/openapi.json>

## Docker 启动

在已安装并启动 Docker Engine 的 Linux 环境中，于项目根目录执行：

```bash
docker build -t server-asset-api:latest .
docker run --rm -p 8000:8000 --name server-asset-api server-asset-api:latest
```

容器内服务监听 `0.0.0.0:8000`，默认将 SQLite 数据库保存在 `/data/assets.db`。验证服务：

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/assets \
  -H "Content-Type: application/json" \
  -d '{"hostname":"web-01","ip":"127.0.0.1","os":"Ubuntu 22.04"}'
curl http://127.0.0.1:8000/assets
```

需要保留容器重建后的数据时，挂载命名卷：

```bash
docker run -d \
  --name server-asset-api \
  -p 8000:8000 \
  -v server-asset-data:/data \
  server-asset-api:latest
```

也可以在启动容器时覆盖数据库路径：

```bash
docker run --rm -p 8000:8000 \
  -e ASSETS_DB_PATH=/data/custom.db \
  server-asset-api:latest
```

`.dockerignore` 会排除虚拟环境、Git 数据、缓存、本地数据库和测试文件，避免把开发环境打进镜像。

## 环境变量

| 变量名 | 是否必需 | 说明 | 默认值 |
|---|---|---|---|
| `ASSETS_DB_PATH` | 否 | 指定 SQLite 数据库文件路径 | 项目目录下的 `assets.db` |

PowerShell 设置示例：

```powershell
$env:ASSETS_DB_PATH = "E:\data\server_assets.db"
.\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

## API

| 方法 | 路径 | 用途 | 成功状态码 |
|---|---|---|---|
| `GET` | `/health` | 检查服务和数据库是否可用 | `200` |
| `POST` | `/assets` | 创建资产 | `201` |
| `GET` | `/assets` | 获取全部资产 | `200` |
| `GET` | `/assets/{asset_id}` | 获取指定资产 | `200` |
| `PATCH` | `/assets/{asset_id}` | 更新指定资产的部分字段 | `200` |
| `DELETE` | `/assets/{asset_id}` | 删除指定资产 | `204` |
| `POST` | `/assets/{asset_id}/inspect` | 对指定资产发起一次巡检 | `200` |
| `GET` | `/assets/{asset_id}/inspections` | 获取指定资产的历史巡检记录 | `200` |

### 创建资产

请求：

```http
POST /assets
Content-Type: application/json
```

```json
{
  "hostname": "web-01",
  "ip": "127.0.0.1",
  "os": "Ubuntu 22.04",
  "environment": "dev"
}
```

字段说明：

- `hostname`：服务器名称，长度 1～100
- `ip`：合法的 IPv4 地址
- `os`：操作系统，长度 1～100
- `environment`：只能使用 `dev`、`test` 或 `prod`，默认值为 `dev`

创建成功返回 `201`，响应包含数据库生成的 `id`。

### 部分更新资产

`PATCH /assets/{asset_id}` 只需要提交要修改的字段，例如：

```json
{
  "environment": "prod"
}
```

### 巡检资产

`POST /assets/{asset_id}/inspect` 会根据资产 IP 构造 `http://{ip}`，使用 `httpx2` 发起异步 HTTP GET 请求，超时时间为 5 秒。

巡检结果包含以下字段：

| 字段 | 说明 |
|---|---|
| `id` | 巡检记录 ID |
| `asset_id` | 对应资产 ID |
| `status_code` | 目标返回的 HTTP 状态码；请求失败或超时时为 `null` |
| `elapsed_ms` | 本次请求耗时，单位毫秒 |
| `error` | `timeout`、`request_failed` 或 `null` |
| `checked_at` | 巡检记录创建时间 |

### 常见错误

- `404`：指定资产不存在
- `422`：请求字段不符合模型校验规则
- `503`：数据库不可用

## 运行测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

当前测试基线为 `39 passed`。

测试命令会通过 `pyproject.toml` 自动统计核心代码覆盖率；覆盖率低于 60% 时，测试命令会返回失败。

## 设计说明

- 请求和响应由 `schemas.py` 中的 Pydantic 模型校验。
- `routers/` 负责 HTTP 参数、状态码和响应处理。
- `services/inspections.py` 负责巡检业务流程；资产 CRUD 当前由路由层调用数据库层完成。
- `db.py` 使用 SQLite，包含 `assets` 和 `inspection_results` 两张表。
- 数据库连接启用外键约束，删除资产时会级联删除对应的巡检记录。
- 应用启动时通过 `lifespan` 初始化数据库，每个请求使用独立的数据库连接并在请求结束后关闭。
