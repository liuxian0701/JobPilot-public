# JobPilot v1.0.0 发布验收报告

验收日期为 2026 年 12 月 5 日。环境为 Windows x64、CPython 3.13.1 和 CPU PyTorch。发布收尾更新了许可、文档和截图。

## 实测结果

| 检查项 | 结果 |
| --- | --- |
| 全新安装 | 新建虚拟环境，按 README 从 PyTorch 官方 CPU 索引安装 `torch==2.15.0+cpu`，其余依赖从 PyPI 安装。网络偶有重试，最终 `pip check` 通过。 |
| 启动和本地访问 | 含中文和空格的源码路径通过初始化与正式启动脚本检查。匿名访问返回 401，登录后首页、静态资源、统计和帖子接口返回 200。空数据库与 HTTP 边界的自动化测试通过。 |
| MCP | stdio 列出四个工具，HTTP 登录后完成真实协议初始化。 |
| 真实采集 | 在隔离源码副本的空库中，从牛客新增 1 篇帖子，失败 0 篇，生成 1 个文本块和 1 个向量。实际帖子和测试数据库留在本地。 |
| BGE 冷缓存 | 从空的独立缓存下载 `BAAI/bge-small-zh-v1.5` 固定版本 `7999e1d3359715c523056ef9478215996d62a620`。默认并行下载遇到连接中断，单线程续试下载齐 10 个文件。发布收尾时，另建空缓存复验 README 的单线程命令，也下载齐 10 个文件。`model.safetensors` 为 95,827,648 字节，SHA-256 与远端元数据一致，为 `354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026`。 |
| BGE 离线检索 | 使用本次下载的缓存通过本地 CPU 模型生成 3 个 512 维向量。Java 并发、TCP 建连、番茄炒蛋三条合成查询的预期结果均排第 1。既有模型缓存和用户数据库均保留。 |
| 展示截图 | 桌面对话、桌面采集和移动深色知识库使用实际前端渲染，面经内容与采集响应均为合成数据。沿用的上游 MCP Inspector 截图展示工具界面及参数示例。 |
| DeepSeek | 缺少 API Key 时的提示已复验。引用归并、跨轮求职目标记忆和会话隔离沿用前次结果；本轮未调用付费接口。 |

## 许可与发布范围
- 对照公开上游 `main`，继承的 7 个完整提交 SHA 全部一致，其原始提交身份信息已经随公开上游历史存在。保留原始提交。 [公开上游提交清单](https://github.com/Infinityay/nowcoder-mcp/commits/main/)
- JobPilot 有权授权的新增代码采用 MIT。上游 README 声明 MIT 并署名 Infinityay。许可正文、适用范围和第三方出处见 [LICENSE](../LICENSE) 与 [第三方署名](../THIRD_PARTY_NOTICES.md)。
- 发布源码快照使用合成展示截图，开发仓库及其历史保留在私有仓库中。

## 已知局限

- 平台验证范围为 Windows x64、CPython 3.13.1。牛客、Hugging Face、包索引和 DeepSeek 的可用性受网络与各服务影响。
- 网页与 MCP HTTP 默认分别绑定本机端口 `8000` 和 `8359`。源码目录用于保存本地 SQLite 和更新锁，必须可写。
- 会话上下文和采集任务报告保存在进程内。新增数据会触发全量索引重建，耗时随知识库规模增长。
- 源码发布包不包含运行依赖 wheel、模型权重、真实采集数据或可选的 Refactoring UI Skill。

## 本地复验

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_release_local.py -v
```

模型冷缓存及网络重试步骤见 [README](../README.md#windows-安装与启动)。
