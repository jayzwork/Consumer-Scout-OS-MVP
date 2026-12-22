# Deployment

## Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with the GitHub account that owns the repository.
2. Choose **Create app**, then deploy from GitHub.
3. Fill in the form:
   - Repository: `jayzwork/Consumer-Scout-OS-MVP`
   - Branch: `main`
   - Main file path: `app.py`
4. Open **Advanced settings** and select Python 3.11 or later.
5. Paste this into **Secrets**, with your own values:

   ```toml
   SCOUT_PUBLIC_DEMO = "true"
   ANTHROPIC_API_KEY = "your-key"
   SCOUT_AI_PASSCODE = "choose-a-long-passcode"
   SCOUT_AI_SESSION_LIMIT = "10"
   ```

   Leave out the last three lines to publish without live AI. The guided demo and all stored research still work.
6. Choose **Deploy**.

### Protect your key

Anyone can open a public app. If you add a key:

- Always set `SCOUT_AI_PASSCODE`. Without it, any visitor can spend your credit.
- Set a monthly spend limit in the Claude Console. The session limit in this app resets when a visitor reloads the page.
- Use a separate key for this app, so you can revoke it without affecting anything else.

Never put a key in a file that Git tracks. If one is ever committed, revoke it at once; deleting the commit is not enough.

### What to expect

- `SCOUT_PUBLIC_DEMO` gives each visitor a private copy of the dataset. Changes disappear when the session ends.
- Without it, all visitors share one database, and that database is lost when the app restarts.
- The app sleeps when unused and takes a moment to wake.

## Scheduled signal refresh

`.github/workflows/refresh-signals.yml` reads three public feeds daily and commits new items to `data/live_signals.json`, which the app loads at start-up. It needs no key.

It pushes to the default branch, so it needs **Settings, Actions, General, Workflow permissions** set to **Read and write**. To turn it off, disable the workflow in the Actions tab.

## Another host

Any host that runs Python works:

```bash
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

Set the variables from `.env.example` in the host's environment. Point `SCOUT_DB_PATH` at persistent storage. The app has no login, so put a private deployment behind your own authentication.

## Database

SQLite needs no server. The schema and seed load on first run. Use **Settings, Data** to download a backup, restore one or reset to the seed dataset.
