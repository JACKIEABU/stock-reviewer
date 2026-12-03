import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Tetapan halaman
st.set_page_config(page_title="Stock Graph Reviewer", page_icon="📈", layout="wide")

st.title("📈 Stock Graph Reviewer (Bursa Malaysia & US)")
st.caption("Analisis teknikal automatik untuk membantu semakan graf saham.")

# Senarai saham contoh untuk mudahkan pengguna
SAHAM_POPULAR = {
    "Maybank (Bursa)": "1155.KL",
    "Public Bank (Bursa)": "1295.KL",
    "Tenaga Nasional (Bursa)": "5347.KL",
    "CIMB Group (Bursa)": "1023.KL",
    "YTL Power (Bursa)": "6742.KL",
    "Apple (US)": "AAPL",
    "NVIDIA (US)": "NVDA",
    "Tesla (US)": "TSLA",
    "Microsoft (US)": "MSFT",
    "Taip Kod Sendiri...": "CUSTOM",
}

# Bahagian Sidebar (Menu Kiri)
with st.sidebar:
    st.header("⚙️ Tetapan Saham")
    pilihan = st.selectbox("Pilih Saham:", list(SAHAM_POPULAR.keys()))

    if SAHAM_POPULAR[pilihan] == "CUSTOM":
        ticker = st.text_input(
            "Masukkan Kod Saham:",
            value="1155.KL",
            help="Untuk Bursa Malaysia, tambah '.KL' di belakang kod nombor (contoh: 1155.KL). Untuk US, taip simbol terus (contoh: AAPL).",
        ).upper().strip()
    else:
        ticker = SAHAM_POPULAR[pilihan]

    tempoh = st.selectbox("Tempoh Data:", ["3mo", "6mo", "1y", "2y"], index=1)
    st.markdown("---")
    st.warning(
        "**Penafian:** Aplikasi ini adalah untuk tujuan pendidikan dan rujukan teknikal sahaja. Ia bukan nasihat pelaburan."
    )

# Fungsi tarik data & kira indikator
@st.cache_data(ttl=300)
def ambil_data(simbol, period):
    saham = yf.Ticker(simbol)
    df = saham.history(period=period)
    if df.empty:
        return None, {}
    info = saham.info

    # Kira EMA 20 & EMA 50
    df["EMA20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["EMA50"] = df["Close"].ewm(span=50, adjust=False).mean()

    # Kira RSI (14)
    delta = df["Close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    df["RSI"] = 100 - (100 / (1 + rs))

    return df, info

if ticker:
    with st.spinner(f"Sedang menarik data untuk {ticker}..."):
        df, info = ambil_data(ticker, tempoh)

    if df is None or len(df) < 20:
        st.error(
            f"Data untuk '{ticker}' tidak dijumpai atau terlalu sedikit. "
            "Pastikan kod betul (contoh Bursa: `1155.KL`, US: `AAPL`)."
        )
    else:
        nama_syarikat = info.get("shortName", ticker)
        matawang = info.get("currency", "")
        harga_semasa = df["Close"].iloc[-1]
        harga_sebelum = df["Close"].iloc[-2]
        perubahan = harga_semasa - harga_sebelum
        peratus_ubah = (perubahan / harga_sebelum) * 100

        # Papar Ringkasan Harga
        st.subheader(f"{nama_syarikat} (`{ticker}`)")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Harga Semasa", f"{matawang} {harga_semasa:.2f}", f"{peratus_ubah:.2f}%")
        col2.metric("RSI (14)", f"{df['RSI'].iloc[-1]:.1f}")

        support = df["Low"].tail(30).min()
        resistance = df["High"].tail(30).max()
        col3.metric("Support (30 Hari)", f"{matawang} {support:.2f}")
        col4.metric("Resistance (30 Hari)", f"{matawang} {resistance:.2f}")

        # Lukis Graf Candlestick + EMA + RSI
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.06,
            row_heights=[0.7, 0.3],
            subplot_titles=("Graf Harga & EMA", "Indikator RSI (14)"),
        )

        # Candlestick
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                name="Harga",
            ),
            row=1,
            col=1,
        )

        # EMA 20 & EMA 50
        fig.add_trace(
            go.Scatter(x=df.index, y=df["EMA20"], line=dict(color="orange", width=1.5), name="EMA 20"),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df["EMA50"], line=dict(color="cyan", width=1.5), name="EMA 50"),
            row=1,
            col=1,
        )

        # RSI
        fig.add_trace(
            go.Scatter(x=df.index, y=df["RSI"], line=dict(color="violet", width=1.5), name="RSI"),
            row=2,
            col=1,
        )
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

        fig.update_layout(
            height=650,
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

        # Enjin Review Automatik
        st.markdown("### 🧠 Review Graf Automatik")
        ema20_now = df["EMA20"].iloc[-1]
        ema50_now = df["EMA50"].iloc[-1]
        rsi_now = df["RSI"].iloc[-1]
        vol_now = df["Volume"].iloc[-1]
        vol_avg = df["Volume"].tail(20).mean()

        ulasan = []
        skor = 0

        # 1. Semak Trend (EMA)
        if harga_semasa > ema20_now and ema20_now > ema50_now:
            ulasan.append("🟢 **Trend Menaik (Uptrend Kuat):** Harga berada di atas EMA 20 dan EMA 50.")
            skor += 2
        elif harga_semasa < ema20_now and ema20_now < ema50_now:
            ulasan.append("🔴 **Trend Menurun (Downtrend):** Harga berada di bawah EMA 20 dan EMA 50.")
            skor -= 2
        else:
            ulasan.append("🟡 **Trend Bercampur / Sideways:** Harga berada di antara garisan purata EMA 20 & EMA 50.")

        # 2. Semak RSI
        if rsi_now >= 70:
            ulasan.append(f"⚠️ **RSI Overbought ({rsi_now:.1f}):** Saham ini mungkin sudah naik terlalu laju dan berisiko membuat pembetulan (*pullback*).")
            skor -= 1
        elif rsi_now <= 30:
            ulasan.append(f"💡 **RSI Oversold ({rsi_now:.1f}):** Tekanan jualan tinggi; berpotensi untuk berlaku lantunan (*rebound*) jika ada sokongan.")
            skor += 1
        else:
            ulasan.append(f"⚪ **RSI Neutral ({rsi_now:.1f}):** Momentum berada dalam keadaan seimbang (antara 30 hingga 70).")

        # 3. Semak Kedudukan Support/Resistance
        jarak_res = ((resistance - harga_semasa) / harga_semasa) * 100
        jarak_sup = ((harga_semasa - support) / harga_semasa) * 100
        if jarak_res < 3:
            ulasan.append(f"🚧 **Menghampiri Resistance:** Harga kurang {jarak_res:.1f}% dari paras rintangan 30 hari ({matawang} {resistance:.2f}). Perhatikan sama ada ia mampu *breakout*.")
        elif jarak_sup < 3:
            ulasan.append(f"🛡️ **Menghampiri Support:** Harga berdekatan paras sokongan 30 hari ({matawang} {support:.2f}). Perhatikan tanda-tanda lantunan.")

        # 4. Semak Volume
        if vol_now > vol_avg * 1.5:
            ulasan.append("🔥 **Volume Tinggi:** Minat belian/jualan hari ini lebih 1.5x ganda berbanding purata 20 hari lepas.")

        for item in ulasan:
            st.write(item)

        # Kesimpulan ringkas
        if skor >= 2:
            st.success("**Rumusan Keseluruhan:** Struktur graf kelihatan **Bullish (Positif)**.")
        elif skor <= -2:
            st.error("**Rumusan Keseluruhan:** Struktur graf kelihatan **Bearish (Lemah)**.")
        else:
            st.info("**Rumusan Keseluruhan:** Struktur graf dalam fasa **Neutral / Menunggu Arah**.")
