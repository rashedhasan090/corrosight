# Publishing CorroSight to GitHub

This repo is ready to push as a new public project under **Md Rashedul Hasan** (suggested repo name: `corrosight`).

## Create the repository

From this directory:

```bash
git init
git add .
git commit -m "Initial release: CorroSight OSINT Provenance Ledger"
git branch -M main
```

### Option A: GitHub CLI

```bash
gh auth login
gh repo create corrosight --public --source=. --remote=origin --push
```

### Option B: GitHub web UI

1. Create a new empty repository (no README) at GitHub, e.g. `rashedhasan090/corrosight`.
2. Then:

```bash
git remote add origin git@github.com:rashedhasan090/corrosight.git
git push -u origin main
```

## PyPI (optional)

If you later want `pip install corrosight`, publish with trusted publishing or tokens using your preferred tool (e.g., `hatch publish`).
