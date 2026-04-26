# 📚 AgentFactory Book Sync

Offline downloader and auto-syncer for the
[AI Agent Factory book](https://agentfactory.panaversity.org/docs/about) by Panaversity.

Downloads all chapters as clean, readable HTML files you can browse **100% offline**.
Run it again anytime — it only fetches **new chapters**, never re-downloads existing ones.

---

## ✨ Features

- **Smart sync** — compares live site against your local copy, downloads only what's new
- **Offline-ready HTML** — clean reading layout with prev/next navigation between chapters
- **NEW badges** — freshly added chapters are highlighted in the index
- **Auto-sync via GitHub Actions** — runs every Monday automatically (optional)
- **Resumable** — safe to interrupt and re-run, never loses progress

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/agentfactory-book-sync.git
cd agentfactory-book-sync
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Download the book
```bash
python download.py
```

Open `AgentFactory_Book/index.html` in your browser — done!

---

## 🔄 Syncing New Chapters

Whenever new chapters are added to the site, just run:

```bash
python download.py
```

It will print a summary like:

```
🔍 Checking site for chapters...

  📚 On site        : 120 chapters
  ✅ Already saved  : 115
  🆕 New to fetch   : 5

⬇️  Downloading 5 chapter(s)...
```

---

## 📋 Commands

| Command | What it does |
|---|---|
| `python download.py` | Download only new chapters |
| `python download.py --check` | See how many new chapters exist (no download) |
| `python download.py --force` | Re-download all chapters from scratch |

---

## 🤖 Automatic Weekly Sync (GitHub Actions)

The repo includes a GitHub Actions workflow (`.github/workflows/sync.yml`) that:

- Runs **every Monday at 9:00 AM UTC**
- Checks for new chapters
- Commits and pushes them automatically if found

To enable it:
1. Push this repo to GitHub
2. Go to **Settings → Actions → General**
3. Make sure "Allow GitHub Actions to create and approve pull requests" is enabled
4. Go to **Settings → Actions → General → Workflow permissions** → set to **Read and write**

You can also trigger it manually from the **Actions** tab at any time.

---

## 📁 Project Structure

```
agentfactory-book-sync/
├── download.py               # Main script
├── requirements.txt          # Python dependencies
├── .gitignore
├── .github/
│   └── workflows/
│       └── sync.yml          # Auto-sync every Monday
└── AgentFactory_Book/        # Generated (gitignored by default)
    ├── index.html            # Browse all chapters
    ├── manifest.json         # Tracks what's downloaded
    └── docs__*.html          # One file per chapter
```

> **Note:** The `AgentFactory_Book/` folder is gitignored by default since it can
> be 100+ MB. If you want GitHub to store the book too (so you can access it from
> any device), remove the `AgentFactory_Book/` line from `.gitignore`.

---

## 💡 Tips

- **Read on any device** — copy the `AgentFactory_Book/` folder to your phone, tablet, or USB drive
- **Keep it in Git** — remove `AgentFactory_Book/` from `.gitignore` and GitHub will store every chapter
- **Check without downloading** — use `--check` to peek at what's new before committing to a download

---

## 📄 License

This tool is for **personal offline reading only**.
All book content belongs to [Panaversity](https://panaversity.org).
