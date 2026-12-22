"""Optional local model for the planner evaluation. Never run by the server."""

import hashlib
from pathlib import Path
from urllib.request import urlretrieve

source = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"
expected = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
if __name__ == "__main__":
    file = Path("qwen.gguf")
    if not file.exists():
        urlretrieve(source, file)
    with file.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError("Unexpected model file. Do not load it.")
    print("Verified", file.name)
