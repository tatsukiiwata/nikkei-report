import streamlit as st
import yfinance as yf
import anthropic
from datetime import datetime

st.set_page_config(page_title="日経平均レポート", page_icon="📈", layout="centered")

st.title("📈 日経平均株価レポート")
st.caption("最新データをAIが分析してレポートを生成します")

# ── サイドバー：期間選択 ──────────────────────────
with st.sidebar:
    st.header("設定")
    period = st.radio(
        "表示期間",
        options=["1mo", "3mo", "6mo", "1y"],
        format_func=lambda x: {"1mo":"1ヶ月","3mo":"3ヶ月","6mo":"6ヶ月","1y":"1年"}[x],
        index=0
    )

# ── データ取得 ────────────────────────────────────
@st.cache_data(ttl=3600)
def fetch_data(period):
    interval = "1d" if period in ["1mo", "3mo"] else "1wk"
    ticker = yf.Ticker("^N225")
    hist = ticker.history(period=period, interval=interval)
    if hist.empty:
        return None
    return hist

if st.button("🔄 データ取得・更新", use_container_width=True, type="primary"):
    st.cache_data.clear()

hist = fetch_data(period)

if hist is None:
    st.error("データの取得に失敗しました。しばらく待ってから再試行してください。")
    st.stop()

# ── 指標計算 ──────────────────────────────────────
latest   = hist.iloc[-1]
prev     = hist.iloc[-2]
current  = round(latest["Close"])
prev_p   = round(prev["Close"])
change   = current - prev_p
chg_pct  = round((change / prev_p) * 100, 2)
high     = round(hist["High"].max())
low      = round(hist["Low"].min())
first    = round(hist.iloc[0]["Close"])
mo_pct   = round(((current - first) / first) * 100, 2)
date_str = latest.name.strftime("%Y年%m月%d日")

# ── メトリクス表示 ────────────────────────────────
st.subheader(f"📅 {date_str}")

col1, col2, col3 = st.columns(3)
col1.metric("現在値", f"{current:,} 円")
col2.metric("前日比", f"{change:+,} 円", f"{chg_pct:+.2f}%")
col3.metric("期間変動率", f"{mo_pct:+.2f}%")

col4, col5 = st.columns(2)
col4.metric("期間高値", f"{high:,} 円")
col5.metric("期間安値", f"{low:,} 円")

# ── チャート ──────────────────────────────────────
st.line_chart(hist["Close"], y_label="円", use_container_width=True)

# ── AIレポート生成 ────────────────────────────────
st.divider()
st.subheader("🤖 AIレポート")

if st.button("レポートを生成する", use_container_width=True):
    api_key = st.secrets.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        st.error("APIキーが設定されていません。管理者に連絡してください。")
        st.stop()

    sign    = "+" if change >= 0 else ""
    mo_sign = "+" if mo_pct >= 0 else ""
    period_label = {"1mo":"1ヶ月","3mo":"3ヶ月","6mo":"6ヶ月","1y":"1年"}[period]

    prompt = f"""以下の日経平均株価データを基に、日本語で市場分析レポートを作成してください。

【データ】
- 現在値: {current:,} 円
- 前日比: {sign}{change:,} 円 ({sign}{chg_pct}%)
- {period_label}高値: {high:,} 円
- {period_label}安値: {low:,} 円
- {period_label}変動率: {mo_sign}{mo_pct}%

以下の構成で、各セクション2〜3文で記述してください:
1. 【現状】前日比の状況
2. 【トレンド】{period_label}の値動きの特徴
3. 【総括】全体的な市場の状態"""

    with st.spinner("AIがレポートを生成中..."):
        try:
            client = anthropic.Anthropic(api_key=api_key)
            message = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=600,
                messages=[{"role": "user", "content": prompt}]
            )
            st.markdown(message.content[0].text)
        except Exception as e:
            st.error(f"レポート生成に失敗しました: {e}")

st.caption("※ 本レポートはAIによる自動生成です。投資判断は自己責任でお願いします。")
