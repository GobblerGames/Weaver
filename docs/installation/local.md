# Local development

```sh
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
python -m src.main
```

Set `CONFIG_PATH=./config.yaml` for local runs. Use `GITHUB_TEST_MODE=true` only for unsigned local webhook testing.
