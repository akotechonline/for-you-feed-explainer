# Push to GitHub (one-time setup)

GitHub CLI is installed but **not logged in** on this machine. Run these commands in PowerShell:

```powershell
cd "c:\Users\Don Rashy\Desktop\XAlgorithms"

# 1. Log in (browser will open)
gh auth login

# 2. Create public repo and push (suggested name)
gh repo create for-you-feed-explainer --public --source=. --remote=origin --push --description "Interactive demo of X's open-source For You feed scoring (synthetic data)"
```

Then update `README.md` clone URL and `docs/SOCIAL_THREAD.md` with your real username.

**Suggested repo title (GitHub display name):**  
`For You Feed Explainer Lab — X Algorithm Portfolio Demo`

**Suggested repository name:** `for-you-feed-explainer`

**Suggested topics (GitHub repo settings):**  
`recommendation-systems`, `streamlit`, `machine-learning`, `portfolio`, `x-algorithm`, `ranking`, `data-science`
