import streamlit as st
import requests
import base64
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
import urllib3

# --- ⚙️ Configuration ---
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Constants & Secrets
GITHUB_TOKEN = st.secrets.get("MY_GITHUB_TOKEN", "REPLACE_ME")
DEFAULT_REPO = "ogihara-hiroki/my-dashboard"
REPO_NAME = st.secrets.get("REPO_NAME", DEFAULT_REPO)
STATUS_FILE = 'status.txt'
TOGGL_TOKEN = st.secrets.get("TOGGL_TOKEN", "REPLACE_ME")
TOGGL_WORKSPACE_ID = st.secrets.get("TOGGL_WORKSPACE_ID", "REPLACE_ME")

# Log sampling interval (seconds)
SAMPLING_INTERVAL = 10 

APP_CATEGORIES = {
    'Automation Studio (設計)': ['automation studio', 'asb_machine', 'safedesigner'],
    'IDE (開発)': ['visual studio', 'vscode', 'intellij', 'pycharm', 'cursor', 'notepad++', 'tortoisegit'],
    'Office/Excel (資料作成)': ['excel', 'word', 'powerpoint', 'google ドキュメント', 'google スプレッドシート', 'google プレゼンテーション'],
    'ブラウザ (調査/メール)': ['chrome', 'edge', 'firefox', 'safari', 'メール', 'gmail', 'outlook'],
    'フォルダ (ファイル操作)': ['エクスプローラー', 'folder', 'finder', 'デスクトップ', 'ダウンロード'],
    'コミュニケーション': ['slack', 'teams', 'zoom', 'discord', 'line'],
    'Idle/Locked (休憩/離席)': ['ロック画面', 'lock screen', 'フォト', 'google フォト'],
    'その他': []
}

st.set_page_config(
    page_title="Work Analysis Pro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 🛠️ Logic ---

def get_github_status():
    """Reads the current status from GitHub to sync the UI."""
    if GITHUB_TOKEN == "REPLACE_ME":
        return "UNKNOWN"
    try:
        url = f"https://api.github.com/repos/{REPO_NAME}/contents/{STATUS_FILE}"
        headers = {"Authorization": f"token {GITHUB_TOKEN}"}
        res = requests.get(url, headers=headers).json()
        if 'content' in res:
            return base64.b64decode(res['content']).decode('utf-8').strip()
    except:
        pass
    return "UNKNOWN"

def update_github_status(status_text):
    """Updates the status.txt file on GitHub to control remote logging."""
    if GITHUB_TOKEN == "REPLACE_ME":
        return
    
    # Initialize session state for status to avoid redundant calls
    if 'last_status' not in st.session_state:
        st.session_state.last_status = None
    
    if st.session_state.last_status == status_text:
        return

    try:
        url = f"https://api.github.com/repos/{REPO_NAME}/contents/{STATUS_FILE}"
        headers = {"Authorization": f"token {GITHUB_TOKEN}"}
        res = requests.get(url, headers=headers).json()
        if 'sha' not in res:
            return
        
        sha = res['sha']
        content = base64.b64encode(status_text.encode('utf-8')).decode('utf-8')
        data = {"message": f"Switch to {status_text}", "content": content, "sha": sha}
        res_put = requests.put(url, headers=headers, json=data)
        if res_put.status_code == 200:
            st.session_state.last_status = status_text
            st.toast(f"GitHub Status Updated: {status_text}", icon="✅")
    except Exception as e:
        st.error(f"GitHub Update Failed: {e}")

@st.cache_data(ttl=600)
def get_pc_analysis(target_date_val, mode="日次"):
    """Fetches and analyzes PC usage logs from GitHub."""
    try:
        url = f"https://raw.githubusercontent.com/{REPO_NAME}/main/pc_usage_log.csv"
        df_log = pd.read_csv(url, encoding='utf-8-sig', names=['timestamp', 'window_title'], header=None)
        df_log['timestamp'] = pd.to_datetime(df_log['timestamp'], errors='coerce')
        df_log = df_log.dropna(subset=['timestamp'])
        
        if mode == "日次":
            df_filtered = df_log[df_log['timestamp'].dt.date == target_date_val].copy()
            period_text = f"({target_date_val})"
        else:
            start_of_week = target_date_val - timedelta(days=target_date_val.weekday())
            end_of_week = start_of_week + timedelta(days=6)
            df_filtered = df_log[(df_log['timestamp'].dt.date >= start_of_week) & (df_log['timestamp'].dt.date <= end_of_week)].copy()
            period_text = f"({start_of_week} 〜 {end_of_week})"
            
        if df_filtered.empty:
            return None, period_text, None
            
        def detect_app(title):
            title = str(title).lower()
            for cat, keywords in APP_CATEGORIES.items():
                if any(kw in title for kw in keywords):
                    return cat
            return 'その他'
            
        df_filtered['アプリ'] = df_filtered['window_title'].apply(detect_app)
        
        # Data for Breakdown
        df_res = df_filtered['アプリ'].value_counts().reset_index()
        df_res.columns = ['アプリ', '合計時間(h)']
        df_res['合計時間(h)'] = round(df_res['合計時間(h)'] * SAMPLING_INTERVAL / 3600, 2)
        
        # Data for Timeline
        df_timeline = df_filtered.copy()
        
        return df_res, period_text, df_timeline
    except Exception as e:
        st.error(f"PC Analysis Failed: {e}")
        return None, "", None

@st.cache_data(ttl=300)
def get_toggl_analysis(target_date_val, mode="日次"):
    """Fetches time entries from Toggl Track API v3."""
    if TOGGL_TOKEN == "REPLACE_ME":
        return None
    try:
        if mode == "日次":
            start_date, end_date = target_date_val.strftime('%Y-%m-%d'), target_date_val.strftime('%Y-%m-%d')
        else:
            start_of_week = target_date_val - timedelta(days=target_date_val.weekday())
            start_date = start_of_week.strftime('%Y-%m-%d')
            end_date = (start_of_week + timedelta(days=6)).strftime('%Y-%m-%d')

        url = f"https://api.track.toggl.com/reports/api/v3/workspace/{TOGGL_WORKSPACE_ID}/summary/time_entries"
        auth = base64.b64encode(f"{TOGGL_TOKEN}:api_token".encode()).decode()
        headers = {"Authorization": f"Basic {auth}", "Content-Type": "application/json"}
        
        payload = {"start_date": start_date, "end_date": end_date}
        res = requests.post(url, headers=headers, json=payload)
        
        if res.status_code != 200:
            if res.status_code == 402:
                st.warning("Toggl API limit reached (402).")
            elif res.status_code == 401:
                st.error("Toggl Authentication failed.")
            return None
        
        raw_data = res.json()
        entries = []
        for item in raw_data:
            title_info = item.get('title', {})
            name = title_info.get('description') or title_info.get('project') or "名称未設定"
            sec = item.get('seconds', 0)
            if sec > 0:
                entries.append({'作業内容': name, '時間(h)': round(sec / 3600, 2)})
        
        if not entries:
            return None
            
        df = pd.DataFrame(entries).groupby('作業内容')['時間(h)'].sum().reset_index()
        return df.sort_values('時間(h)', ascending=False)
    except Exception as e:
        st.error(f"Toggl Fetch Error: {e}")
        return None

# --- 🎨 UI Components ---

# --- 🎨 UI Components ---

# Custom CSS for Premium Look
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=Outfit:wght@300;500;700&display=swap');

    .stApp {
        background: radial-gradient(circle at top right, #1a1a2e, #16213e);
        color: #e0e0e0;
        font-family: 'Outfit', sans-serif;
    }
    
    [data-testid="stSidebar"] {
        background-color: rgba(26, 26, 46, 0.8);
        backdrop-filter: blur(10px);
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }

    .main .block-container {
        padding-top: 2rem;
    }

    /* Glass Cards for Metrics */
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 20px !important;
        border-radius: 16px !important;
        backdrop-filter: blur(12px);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        transition: transform 0.3s ease;
    }
    
    div[data-testid="stMetric"]:hover {
        transform: translateY(-5px);
        border-color: rgba(0, 210, 255, 0.3);
    }

    /* Titles and Headers */
    h1 {
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        background: linear-gradient(90deg, #00d2ff 0%, #3a7bd5 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -1px;
    }

    /* Tabs Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        height: 45px;
        background-color: rgba(255, 255, 255, 0.05);
        border-radius: 8px 8px 0px 0px;
        color: #888;
        padding-top: 10px;
        padding-bottom: 10px;
    }

    .stTabs [aria-selected="true"] {
        background-color: rgba(0, 210, 255, 0.1) !important;
        color: #00d2ff !important;
        border-bottom: 2px solid #00d2ff !important;
    }

    /* Indicators */
    .status-dot {
        height: 10px;
        width: 10px;
        border-radius: 50%;
        display: inline-block;
        margin-right: 5px;
    }
    .status-online { background-color: #00ff88; box-shadow: 0 0 10px #00ff88; }
    .status-offline { background-color: #ff4b4b; box-shadow: 0 0 10px #ff4b4b; }
    .status-warn { background-color: #ffa500; box-shadow: 0 0 10px #ffa500; }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/dashboard.png", width=80)
    st.header("📊 Settings")
    analysis_mode = st.radio("Range Selection:", ["日次", "週次"])
    target_date = st.date_input("Select Target Date:", date.today())
    
    st.markdown("---")
    st.header("🔌 System Health")
    
    # GitHub Health
    github_status_val = get_github_status()
    gh_class = "status-online" if github_status_val != "UNKNOWN" else "status-warn"
    st.markdown(f"**GitHub:** <span class='status-dot {gh_class}'></span> Connected", unsafe_allow_html=True)
    
    # Toggl Health
    tg_class = "status-online" if TOGGL_TOKEN != "REPLACE_ME" else "status-offline"
    st.markdown(f"**Toggl API:** <span class='status-dot {tg_class}'></span> {'Active' if tg_class == 'status-online' else 'Missing Token'}", unsafe_allow_html=True)

    st.markdown("---")
    st.header("🎮 Remote Control")
    
    # Sync initial state
    if 'logger_active' not in st.session_state:
        st.session_state.logger_active = (github_status_val == "ON")
    
    is_logging = st.toggle("Enable PC Tracking", value=st.session_state.logger_active, help="Triggers the remote logger via GitHub")
    
    if is_logging != st.session_state.logger_active:
        status_text = "ON" if is_logging else "OFF"
        update_github_status(status_text)
        st.session_state.logger_active = is_logging

    if is_logging:
        st.success("Remote Logger: ACTIVE", icon="📡")
    else:
        st.info("Remote Logger: STANDBY", icon="💤")

# Main Content
st.title(f"🚀 Work Analysis Pro")
st.caption(f"Analyzing {analysis_mode} data for {target_date}")

# Fetch Data
df_pc, period_text, df_timeline = get_pc_analysis(target_date, analysis_mode)
df_toggl = get_toggl_analysis(target_date, analysis_mode)

# Summary Metrics Layer
m1, m2, m3 = st.columns(3)

# Exclude Idle from Total PC Active Time for metrics
total_pc = 0
if df_pc is not None:
    total_pc = df_pc[df_pc['アプリ'] != 'Idle/Locked (休憩/離席)']['合計時間(h)'].sum()

total_toggl = df_toggl['時間(h)'].sum() if df_toggl is not None else 0
gap = round(total_pc - total_toggl, 2)

with m1:
    st.metric("Total Active PC Time", f"{round(total_pc, 1)}h", help="Excludes Idle/Locked time")
with m2:
    st.metric("Total Toggl Tracked", f"{round(total_toggl, 1)}h")
with m3:
    delta_val = f"{round(gap/total_pc*100, 1)}%" if total_pc > 0 else "0%"
    st.metric("Efficiency Gap", f"{gap}h", delta=delta_val, delta_color="inverse")

# Detailed Analysis
st.markdown("---")
tab1, tab2, tab3 = st.tabs(["💻 PC Logs", "⏱️ Toggl Entries", "📈 Activity Timeline"])

with tab1:
    if df_pc is not None:
        st.subheader(f"Internal Usage Breakdown {period_text}")
        c1, c2 = st.columns([2, 1])
        with c1:
            fig_pc = px.pie(
                df_pc, values='合計時間(h)', names='アプリ', 
                hole=0.6, color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_pc.update_layout(
                margin=dict(t=30, b=0, l=0, r=0), 
                showlegend=True,
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color="#ffffff")
            )
            st.plotly_chart(fig_pc, use_container_width=True)
        with c2:
            st.dataframe(df_pc.sort_values('合計時間(h)', ascending=False), use_container_width=True, hide_index=True)
    else:
        st.info(f"No PC logs found for {target_date}.")

with tab2:
    if df_toggl is not None:
        st.subheader(f"Manual Time Entries {analysis_mode}")
        c3, c4 = st.columns([2, 1])
        with c3:
            fig_toggl = px.bar(
                df_toggl, x='作業内容', y='時間(h)', color='作業内容', 
                text_auto=True, color_discrete_sequence=px.colors.qualitative.Set2
            )
            fig_toggl.update_layout(
                margin=dict(t=30, b=0, l=0, r=0),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color="#ffffff")
            )
            st.plotly_chart(fig_toggl, use_container_width=True)
        with c4:
            st.dataframe(df_toggl, use_container_width=True, hide_index=True)
    else:
        st.warning(f"No Toggl records found for {target_date}.")

with tab3:
    if df_timeline is not None:
        st.subheader(f"Activity Distribution {period_text}")
        # Create a timeline chart
        df_timeline['hour'] = df_timeline['timestamp'].dt.hour
        fig_time = px.histogram(
            df_timeline, x='timestamp', color='アプリ',
            nbins=48, # 30 min intervals
            color_discrete_map={cat: px.colors.qualitative.Pastel[i%len(px.colors.qualitative.Pastel)] for i, cat in enumerate(APP_CATEGORIES.keys())}
        )
        fig_time.update_layout(
            margin=dict(t=30, b=0, l=0, r=0),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color="#ffffff"),
            xaxis_title="Time of Day",
            yaxis_title="Samples (Activity Density)",
            bargap=0.1
        )
        st.plotly_chart(fig_time, use_container_width=True)
        st.caption("This chart shows the density of PC activity categorized by application type throughout the selected period.")
    else:
        st.info("Detailed timeline data not available for the selected view.")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #888; font-size: 0.8rem;'>
    Powered by Streamlit & Toggl API | Refined for 100% Productivity Clarity<br>
    © 2026 Work Analysis Pro
</div>
""", unsafe_allow_html=True)
