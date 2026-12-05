# 第三方署名与来源

JobPilot 有权授权的新增代码采用 MIT，许可正文见 [LICENSE](LICENSE)。以下材料沿用各自的许可与署名。

## NowCoder MCP

JobPilot 基于 **Infinityay** 的 [nowcoder-mcp](https://github.com/Infinityay/nowcoder-mcp)，继承基准为 [`5b46b9c`](https://github.com/Infinityay/nowcoder-mcp/commit/5b46b9c9d5296f002db30e9574c8c1ef197bbfda)。继承材料包括 `nowcoder_mcp.py`、MCP API 文档和 `imgs/mcp_inspector.png`。上游 [README](https://github.com/Infinityay/nowcoder-mcp/blob/5b46b9c9d5296f002db30e9574c8c1ef197bbfda/README.md#license) 声明 MIT 并署名 Infinityay。继承部分的许可正文见 [LICENSE](LICENSE)。

## 模型与运行依赖

- [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5/tree/7999e1d3359715c523056ef9478215996d62a620) 由北京智源人工智能研究院（BAAI）发布，模型卡标注 MIT。应用运行前从上游下载固定版本，源码包不包含模型权重。
- Python 运行依赖及传递依赖列在 [Windows 依赖锁定文件](requirements-win-cpu.txt)。安装从 PyPI 和 PyTorch 官方 CPU 索引分别获取发行包，按各发行包自己的许可证和随附声明使用。制作含依赖的离线安装包时，应按所包含的实际 wheel 另行保留其许可证、版权及第三方声明。
- 牛客与 DeepSeek 是外部服务，分别提供采集来源和模型接口。项目测试用的真实采集数据库留在本地，JobPilot 展示截图使用合成数据。

安装环境中直接依赖的许可核查依据为所锁定 wheel 的 `METADATA` 和随附文件。

| 依赖 | 许可与声明 |
| --- | --- |
| FastAPI、Pydantic | MIT，随 wheel 附 `LICENSE`。 |
| Starlette、Uvicorn | BSD-3-Clause，随 wheel 附 `LICENSE.md`。 |
| FastMCP、Requests、Sentence Transformers、Hugging Face Hub | Apache-2.0，随 wheel 附许可证。Requests 和 Sentence Transformers 另附 `NOTICE` 或 `NOTICE.txt`。 |
| NumPy、PyTorch CPU | wheel 包含多项第三方许可。再分发时需以实际 wheel 的许可文件清单为准。 |

## 设计参考与前端资源

- 可访问性相关设计参考了 Edison Li 的 [Refactoring UI Skill](https://github.com/edisonmbli/refactoring-ui-skill/tree/6a699669ce391c7901ca74a9935bc3641eceb496)。该 Skill 自身编写的材料使用 MIT，原始声明为 `Copyright (c) 2026 Edison Li`。Skill 是可选开发工具，克隆目录不随 JobPilot 分发。 [Skill 许可证](https://github.com/edisonmbli/refactoring-ui-skill/blob/6a699669ce391c7901ca74a9935bc3641eceb496/LICENSE) · [Skill 署名](https://github.com/edisonmbli/refactoring-ui-skill/blob/6a699669ce391c7901ca74a9935bc3641eceb496/ATTRIBUTION.md)
- Skill 参考 Adam Wathan 与 Steve Schoger 的 [《Refactoring UI》](https://www.refactoringui.com/)。该书有独立版权，Skill 的 MIT 许可范围是 Skill 作者自己的材料。JobPilot 设计说明引用其指导原则，核查未发现随项目分发的书籍图文或 Skill 文件。
- JobPilot 字体由系统字体栈提供。`web/static` 随项目分发的 SVG 为 `icons.svg`、`mark.svg`、`journey.svg`，仓库中未发现这些文件引用第三方 SVG 库或字体文件的证据。
