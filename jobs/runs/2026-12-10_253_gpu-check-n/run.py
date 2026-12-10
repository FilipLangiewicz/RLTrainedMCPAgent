"""Check that the account nataliachoszczyk gets two T4 GPUs from Kaggle and that they compute."""
import subprocess
import time

import torch

subprocess.run(["nvidia-smi"], check=False)
print("torch", torch.__version__, "cuda", torch.cuda.is_available(), "gpus", torch.cuda.device_count(), flush=True)
for i in range(torch.cuda.device_count()):
    a = torch.randn(4096, 4096, device=f"cuda:{i}", dtype=torch.float16)
    torch.cuda.synchronize(i)
    start = time.time()
    for _ in range(20):
        a @ a
    torch.cuda.synchronize(i)
    print(i, torch.cuda.get_device_name(i), "20 matmuls in", round(time.time() - start, 3), "s", flush=True)
