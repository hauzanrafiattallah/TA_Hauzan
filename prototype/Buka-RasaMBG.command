#!/bin/zsh
cd "${0:A:h}" || exit 1
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
if curl -fsS http://127.0.0.1:8501/_stcore/health 2>/dev/null | grep -q ok; then
  open http://127.0.0.1:8501
else
  exec "$HOME/.venvs/mbg-sidang/bin/python" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless false --browser.gatherUsageStats false --theme.base light --theme.primaryColor "#00745c"
fi
