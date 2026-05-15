# Put this on GitHub

Everything is committed locally. You just need to log in and push once.

### Step 1 — Open PowerShell in this folder

```powershell
cd "c:\Users\Don Rashy\Desktop\XAlgorithms"
```

### Step 2 — Log into GitHub (browser opens)

```powershell
gh auth login
```

Pick GitHub.com → HTTPS → login in the browser (account: **akotechonline**).

### Step 3 — Create the repo and push

```powershell
gh repo create for-you-feed-explainer --public --source=. --remote=origin --push --description "A friendly demo of how X's open For You feed turns predictions into ranked posts (synthetic data)"
```

Your repo will be: **https://github.com/akotechonline/for-you-feed-explainer**

### Step 4 — Polish on GitHub (optional)

Set the repo **description** to something like:  
*Interactive demo of X's open-source For You feed scoring — synthetic data, Streamlit UI.*

**Suggested display title:** For You Feed Explainer Lab  

**Tags:** `recommendation-systems`, `streamlit`, `machine-learning`, `portfolio`, `data-science`

Add your social links in the repo **About** section (website: `https://x.com/akotechonline`).
