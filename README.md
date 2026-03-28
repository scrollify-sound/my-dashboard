# 🚀 Work Analysis Pro v2.0

> **Empowering Productivity through Data-Driven Insights.**

Work Analysis Pro is a premium executive dashboard that correlates your PC activity logs with manual Toggl Track entries to visualize efficiency, identify activity gaps, and provide a 360-degree view of your workday.

![Dashboard Preview](https://img.icons8.com/fluency/240/dashboard.png)

## ✨ Premium Features

-   **💎 Glassmorphism Interface**: A state-of-the-art UI with blurred surfaces, vibrant gradients, and responsive layouts.
-   **📈 Activity Timeline**: High-resolution distribution chart showing *exactly when* and *how* you worked throughout the day.
-   **🛡️ System Health Monitor**: Real-time connectivity status for GitHub and Toggl API integrations.
-   **🧩 Smart Categorization**: Advanced keyword matching for IDEs, Design tools, Browser activity, and Japanese application titles.
-   **📡 Remote Control**: Bi-directional synchronization with your PC logger via GitHub webhooks/API.
-   **⚖️ Efficiency Gap Analysis**: Automatic calculation of "Manual Tracks" vs "Active PC Time" to highlight untracked work.

## 🛠️ Setup & Configuration

### 1. Requirements
- Python 3.9+
- GitHub Personal Access Token (`repo` scope)
- Toggl Track API Token & Workspace ID

### 2. Quick Start
```bash
pip install -r requirements.txt
streamlit run app.py
```

### 3. Secrets Management
Configure your `.streamlit/secrets.toml` with the following:

```toml
MY_GITHUB_TOKEN = "ghp_xxxxxxxxxxxx"
REPO_NAME = "username/repo"
TOGGL_TOKEN = "xxxxxxxxxxxxxxxx"
TOGGL_WORKSPACE_ID = "1234567"
```

## 📊 Logic Engine

-   **Sampling**: Default 10s intervals for high-fidelity activity logs.
-   **Categorization**: Multi-language support (English/Japanese) for window titles.
-   **Exclusion**: "Idle/Locked" states are automatically filtered from productivity metrics but visible in the breakdown.

---
*Built for those who value every second.*
