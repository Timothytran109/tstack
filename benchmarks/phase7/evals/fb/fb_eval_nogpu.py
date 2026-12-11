"""Run `fb eval` unchanged except that GPU requests are disabled.

The FeatureBench dataset sets cuda_visible_devices="6,7" for sphinx and seaborn, so the
harness asks Docker for GPUs, which Docker Desktop on macOS cannot provide
("failed to discover GPU vendor from CDI"). Neither test suite uses a GPU.
"""
import sys
import featurebench.harness.utils as hu
from featurebench.utils.runtime_config import parse_docker_runtime_config

def _no_gpu(repo_settings):
    cfg = parse_docker_runtime_config(repo_settings)
    cfg["need_gpu"] = False
    return cfg

hu.parse_docker_runtime_config = _no_gpu
from featurebench.cli import main
sys.exit(main(["eval", *sys.argv[1:]]))
