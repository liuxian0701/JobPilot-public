# JobPilot v1.0.0

JobPilot 是面向个人的面试准备工作台。它把散落在牛客上的面经变成本地可搜索的知识库，在回答岗位准备、常见考点和学习路线问题时附上原文片段，方便回到原帖核对。

- **智能对话**支持最近三轮上下文与求职目标记忆。回答支持 Markdown、复制和逐条引用，网页显示实际工具调用及结果摘要。
- **面经知识库**支持关键词搜索、分页、全文查看和原帖跳转。检索使用中文 BGE 向量、关键词加权及同帖片段数量限制。
- **数据采集**通过原有牛客 MCP 工具处理每批 1–10 篇帖子，报告新增、重复和失败，随后同步文本块和向量。
- **本机运行**使用单进程 FastAPI 和 SQLite，原生 HTML、CSS、JavaScript 无需前端构建，支持移动布局和深浅主题。

## 界面实拍

以下截图使用合成面经和模拟采集结果，展示应用界面和操作流程。

| 智能对话 | 数据采集 |
| --- | --- |
| ![桌面聊天首页](imgs/jobpilot-chat.png) | ![桌面采集结果](imgs/jobpilot-collection.png) |

[移动端深色知识库截图](imgs/jobpilot-library.png)

## v1.0.0 项目成果

- 打通面经采集、SQLite 入库、BGE 向量索引与带引用问答。
- 在 Windows 全新环境验证安装和启动，从空库完成真实采集与索引，并通过 BGE 冷缓存下载和离线检索。
- 提供桌面与移动端工作台、Windows CPU 依赖锁和可复验的发布记录。 [发布验收报告](docs/release-v1.0.0.md)

## 系统架构

```mermaid
flowchart LR
    Browser["本机浏览器"] -->|"回环 HTTP + 本地登录"| API["FastAPI · 对话、知识库、采集"]
    API --> Agent["JobPilot Agent"]
    API --> DB[("SQLite · 帖子、片段和向量")]
    API --> Update["采集与索引更新"]
    Agent --> DeepSeek["DeepSeek API"]
    Agent --> Search["语义检索 · BGE / CPU"]
    Agent --> Update
    Search --> DB
    Update -->|"stdio"| MCP["FastMCP · 牛客搜索和详情"]
    MCP --> NowCoder["牛客网"]
    Update --> Embed["切分 · BGE 向量化"]
    Embed --> DB
```

## Agent 执行流程

```mermaid
flowchart TD
    Q["收到已认证的提问"] --> Context["读取会话 · 解析追问和求职目标"]
    Context --> Decision{"DeepSeek 选择工具或回答"}
    Decision -->|"工具调用"| Tools["执行本地检索、统计或采集更新"]
    Tools --> Summary["记录状态和摘要 · 将结果交回模型"]
    Summary --> Decision
    Decision -->|"最终回答"| Cite["核对引用 · 保存最近三轮及求职目标"]
    Cite --> UI["返回回答、引用和执行记录"]
    Decision -->|"失败或达到决策上限"| Error["返回错误与已记录的执行步骤"]
```

## 项目结构

| 路径 | 职责 |
| --- | --- |
| `start_jobpilot.py`、`init_db.py`、`local_access.py` | Windows 本地启动、幂等建表、回环服务基本认证 |
| `app.py`、`knowledge_api.py` | FastAPI 首页、会话、帖子、统计以及采集任务 |
| `agent.py`、`llm_client.py`、`rag_answer.py`、`execution_trace.py` | Agent 工具调度、模型调用、上下文、引用核对、执行记录 |
| `nowcoder_mcp.py`、`collect_posts.py`、`update_knowledge.py` | MCP 搜索与详情、入库去重、索引更新和互斥 |
| `embedding_model.py`、`build_chunks.py`、`build_embeddings.py`、`semantic_search.py` | 下载指定 BGE 版本、切分、向量化、语义检索 |
| `import_posts.py`、`query_posts.py` | 本地 JSON 导入、命令行查询 |
| `web/`、`imgs/`、`docs/`、`tests/` | 原生网页、截图、API/设计/验收文档和测试 |

技术栈为 Python、FastAPI、Uvicorn、Pydantic、FastMCP、Requests、SQLite、NumPy、Sentence Transformers、PyTorch CPU 和 DeepSeek。索引与检索使用 `BAAI/bge-small-zh-v1.5`。 [BGE 模型说明](https://huggingface.co/BAAI/bge-small-zh-v1.5)

## Windows 安装与启动

将 JobPilot v1.0.0 源码解压到当前用户可写的目录，并在源码根目录打开 PowerShell。应用在根目录创建 `.venv`、`jobpilot.db` 和采集锁文件，下载模型也需要对所选缓存目录有写权限。验收环境使用 **Windows x64、CPython 3.13.1**，依赖锁定文件也以该组合为目标。

### 1. 创建虚拟环境

```powershell
python --version
python -m venv .venv
```

### 2. 安装 CPU 版 PyTorch 与锁定依赖

第一条命令从官方 CPU 索引安装 PyTorch，第二条使用锁定文件安装应用和传递依赖。 [PyTorch 官方安装说明](https://pytorch.org/get-started/locally/)

```powershell
.\.venv\Scripts\python.exe -m pip --isolated install --no-deps --index-url https://download.pytorch.org/whl/cpu "torch==2.15.0+cpu"
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple -r requirements-win-cpu.txt
.\.venv\Scripts\python.exe -m pip check
```

### 3. 下载模型和初始化数据库

```powershell
.\.venv\Scripts\python.exe embedding_model.py
.\.venv\Scripts\python.exe init_db.py
```

下载脚本会把固定提交的模型写入 Hugging Face 缓存。若设置 `HF_HOME`，下载和运行时使用同一路径。初始化会创建三张空表，重复运行可保留已有记录。空库启动后统计显示 0，可从网页「数据采集」开始充实索引。

第一次下载时，约 96 MB 的权重和配置文件会从 Hugging Face 写入缓存。若需要验证冷缓存下载，在新的 PowerShell 窗口运行以下命令，并在同一窗口启动应用，以便建索引和检索使用同一份缓存。

```powershell
$env:HF_HOME = Join-Path $env:TEMP ("jobpilot-bge-" + [guid]::NewGuid())
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME "hub"
$env:HF_XET_CACHE = Join-Path $env:HF_HOME "xet"
$env:SENTENCE_TRANSFORMERS_HOME = $env:HF_HUB_CACHE
$env:HF_HUB_OFFLINE = "0"
$env:TRANSFORMERS_OFFLINE = "0"
.\.venv\Scripts\python.exe embedding_model.py
```

如果下载超时或连接被重置，保留同一缓存并重跑。若并行下载反复中断，可在同一终端使用以下单线程重试命令。它沿用应用固定的模型版本和文件清单。

```powershell
$env:HF_HUB_DISABLE_XET = "1"
$env:HF_HUB_ETAG_TIMEOUT = "20"
$env:HF_HUB_DOWNLOAD_TIMEOUT = "60"
.\.venv\Scripts\python.exe -c "from embedding_model import MODEL_NAME, MODEL_REVISION; from huggingface_hub import snapshot_download; print(snapshot_download(repo_id=MODEL_NAME, revision=MODEL_REVISION, allow_patterns=['*.json', '*.txt', 'model.safetensors'], max_workers=1))"
```

### 4. 输入密码与启动

```powershell
.\.venv\Scripts\python.exe start_jobpilot.py
```

终端会隐藏输入本地登录密码和 DeepSeek API Key。也可在已配置 `JOBPILOT_LOCAL_PASSWORD`、`DEEPSEEK_API_KEY` 的终端启动。两者分别用于本地登录和远程模型调用。网页登录用户名为 `jobpilot`。如果跳过 DeepSeek Key，仍可浏览和采集面经。聊天请求会返回配置提示。请勿将密钥写进前端、提交到 Git 或放入命令行参数。Key 仅由后端用来调用 DeepSeek，提问、近期上下文和检索片段会随模型请求发送。

启动后打开 [JobPilot 工作台](http://127.0.0.1:8000/)。网页默认使用端口 `8000`，可选的 MCP HTTP 使用端口 `8359`。两者均绑定回环地址，并要求本地认证。若端口已被旧实例占用，请回到对应终端按 Ctrl+C 停止旧实例，再启动服务。保持单进程运行，避免端口转发、公共反向代理或隧道。

### 首次采集与查看

1. 登录工作台，打开「数据采集」。输入岗位或技术关键词，例如 `Java 后端面经`，首次建议将处理数量设为 `1`，然后点击「开始采集」。
2. 等待结果显示「索引已更新」，检查新增、重复和失败数量。如果只找到重复帖子，可更换关键词。
3. 打开「面经知识库」，按标题或正文关键词搜索。点击帖子可查看全文和原帖链接。配置了 DeepSeek Key 后，也可在「智能对话」里提问并查看回答引用。

### 原有 MCP 用法

```powershell
.\.venv\Scripts\python.exe nowcoder_mcp.py
```

默认使用 stdio。添加 `--http` 可使用本机 `http://127.0.0.1:8359/mcp`，客户端需支持 HTTP Basic Auth，用户名同样为 `jobpilot`。工具名称、参数和示例见 [MCP API 文档](docs/api.md)。

## 界面维护

Refactoring UI Skill 只用于 UI 开发与评审。若项目下还没有 `.refactoring-ui`，在根目录安装固定版本并打开 AGENTS.md 指定的 Skill 文件。 [Refactoring UI Skill 上游](https://github.com/edisonmbli/refactoring-ui-skill)

```powershell
git clone https://github.com/edisonmbli/refactoring-ui-skill.git .refactoring-ui
git -C .refactoring-ui checkout --detach 6a699669ce391c7901ca74a9935bc3641eceb496
Get-Content .refactoring-ui/skills/refactoring-ui/SKILL.md
```

## 验收与限制

完整结果见 [v1.0.0 发布验收报告](docs/release-v1.0.0.md)，包括全新环境安装、冷缓存下载、实际采集和检索，以及本轮沿用的历史测试。

- 会话上下文和最近 64 次采集报告存在服务进程内。重启后浏览器可保留显示记录，服务端历史和采集报告会清空。
- 采集能力受牛客上游接口及内容可用性影响。新增数据会触发全量索引重建，知识库越大耗时越长。
- 回答质量受知识库和模型影响。引用提供核对入口，历史面经无法代表当前招聘状态。
- 后续可以考虑增量索引、备份与恢复、可选的本地会话持久化，以及更系统的检索质量回归。

## 许可证

JobPilot 有权授权的新增代码及继承的 NowCoder MCP 材料采用 MIT。许可范围、原作者署名和第三方许可说明见 [LICENSE](LICENSE) 与 [第三方署名](THIRD_PARTY_NOTICES.md)。
