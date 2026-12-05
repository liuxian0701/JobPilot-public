"""Pinned model shared by the downloader, index builder and search."""
MODEL_NAME = "BAAI/bge-small-zh-v1.5"
MODEL_REVISION = "7999e1d3359715c523056ef9478215996d62a620"


if __name__ == "__main__":
    from huggingface_hub import snapshot_download

    snapshot_download(repo_id=MODEL_NAME, revision=MODEL_REVISION, allow_patterns=[
        "*.json", "*.txt", "model.safetensors",
    ])
    print("Embedding 模型已就绪。")
