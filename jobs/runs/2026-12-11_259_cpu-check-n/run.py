"""Check that the account nataliachoszczyk can run a CPU job, because its GPU jobs stay in the Kaggle queue."""
import os
import platform

print("cpu check ok", platform.python_version(), "cpus", os.cpu_count(), flush=True)
