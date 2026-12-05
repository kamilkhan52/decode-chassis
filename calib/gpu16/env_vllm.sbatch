#!/bin/bash
#SBATCH -J dc-vllmenv
#SBATCH -p all
#SBATCH --exclude=smith-gpu1,smith-gpu2
#SBATCH --no-requeue
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 02:00:00
#SBATCH -o /home/kamil/decode-chassis/exp16/env_%j.out
# EXP16: vLLM 0.8.5.post1 venv and the two FP8 checkpoints (CPU node; idempotent).
set -u
ROOT=/home/kamil/decode-chassis/exp16
ENV=$ROOT/venv
export PIP_CACHE_DIR=$ROOT/pipcache HF_HOME=$ROOT/hf HF_HUB_ENABLE_HF_TRANSFER=0
mkdir -p $ROOT; cd $ROOT
echo "node $(hostname) $(date)"; curl -sI https://pypi.org/simple/ | head -1 || echo "NO INTERNET"
[ -x $ENV/bin/python ] || /usr/local/mambaforge-24.1.2/bin/python3 -m venv $ENV
. $ENV/bin/activate
pip install -q --upgrade pip wheel setuptools
python -c "import vllm" 2>/dev/null || pip install -q "vllm==0.8.5.post1"
python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda)"
for m in Qwen/Qwen3-8B-FP8 Qwen/Qwen3-30B-A3B-FP8; do
  python - "$m" <<'PY'
import sys
from huggingface_hub import snapshot_download
p = snapshot_download(sys.argv[1], allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "tokenizer*"])
print("downloaded", sys.argv[1], p)
PY
done
du -sh $ROOT/hf $ENV
echo ENV_DONE
