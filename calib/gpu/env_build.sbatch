#!/bin/bash
#SBATCH -J dc-mlaenv
#SBATCH -p all
#SBATCH --exclude=smith-gpu1,smith-gpu2
#SBATCH --no-requeue
#SBATCH -c 16
#SBATCH --mem=48G
#SBATCH -t 02:00:00
#SBATCH -o /home/kamil/decode-chassis/exp07/env_build_%j.out
# EXP07: build the MLA benchmark environment (CPU node; no GPU needed). Idempotent: finished steps are skipped.
set -u
ROOT=/home/kamil/decode-chassis/exp07
ENV=$ROOT/venv
export CUDA_HOME=/usr/local/cuda-12.4 PATH=/usr/local/cuda-12.4/bin:/usr/local/git-2.46.0/bin:$PATH
export TORCH_CUDA_ARCH_LIST="8.9;9.0" MAX_JOBS=16 PIP_CACHE_DIR=$ROOT/pipcache
cd $ROOT
echo "node $(hostname) $(date)"; curl -sI https://pypi.org/simple/ | head -1 || echo "NO INTERNET on compute node"
if [ ! -x $ENV/bin/python ]; then /usr/local/mambaforge-24.1.2/bin/python3 -m venv $ENV; fi
. $ENV/bin/activate
pip install -q --upgrade pip wheel setuptools ninja packaging numpy
python -c "import torch" 2>/dev/null || pip install -q torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
python -c "import torch, triton; print('torch', torch.__version__, 'cuda', torch.version.cuda, 'triton', triton.__version__)"
# FlashInfer (JIT; kernels compile on first use on the GPU node with nvcc 12.4). --no-deps keeps torch 2.6.
python -c "import flashinfer" 2>/dev/null || pip install -q --no-deps flashinfer-python || echo "FLASHINFER latest failed"
python -c "import flashinfer; print('flashinfer', flashinfer.__version__); import flashinfer.mla" 2>&1 | tail -2 || true
python -c "import flashinfer.mla" 2>/dev/null || { pip install -q --no-deps "flashinfer-python==0.2.5" && echo "fell back to flashinfer 0.2.5"; }
pip install -q --no-deps einops tqdm requests pynvml nvidia-ml-py apache-tvm-ffi 2>/dev/null; pip install -q click 2>/dev/null
python -c "import flashinfer, flashinfer.mla; print('flashinfer OK', flashinfer.__version__)" 2>&1 | tail -3
# FlashMLA from source (Hopper kernels only; SM100 disabled because nvcc is 12.4).
if ! python -c "import flash_mla" 2>/dev/null; then
  [ -d FlashMLA ] || git clone -q https://github.com/deepseek-ai/FlashMLA.git
  cd FlashMLA; git submodule update --init --recursive -q
  export FLASH_MLA_DISABLE_SM100=1
  pip install -q --no-build-isolation -v . > ../flashmla_build_head.log 2>&1 && echo "FlashMLA HEAD built $(git rev-parse HEAD)" || {
    echo "FlashMLA HEAD failed (tail below); trying the last commit before 2025-04-01"; tail -15 ../flashmla_build_head.log
    git checkout -q $(git rev-list -n 1 --before=2025-04-01 HEAD); git submodule update --init --recursive -q
    pip install -q --no-build-isolation -v . > ../flashmla_build_old.log 2>&1 && echo "FlashMLA old built $(git rev-parse HEAD)" || { echo "FlashMLA old failed"; tail -15 ../flashmla_build_old.log; }
  }
  git rev-parse HEAD > ../flashmla_commit.txt; cd ..
fi
python -c "import flash_mla; print('flash_mla OK')" 2>&1 | tail -2
# Triton interpreter smoke test of our generic kernel on CPU (correctness of indexing only).
pip list 2>/dev/null | grep -i -E "^(torch|triton|flashinfer|flash.mla) " ; echo "done $(date)"
