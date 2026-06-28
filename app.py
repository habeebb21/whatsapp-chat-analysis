from __future__ import annotations

import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st

import helper
import preprocessor

st.set_page_config(page_title="WhatsApp Chat Analyzer", page_icon="💬", layout="wide")


def decode_uploaded_file(uploaded_file):
    raw_bytes = uploaded_file.getvalue()
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "cp1252", "latin-1"):
        try:
            return raw_bytes.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return None, None


def render_metric_grid(num_messages, words, num_media_messages, num_links):
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Messages", f"{num_messages:,}")
    col2.metric("Words", f"{words:,}")
    col3.metric("Media items", f"{num_media_messages:,}")
    col4.metric("Links shared", f"{num_links:,}")


def plot_line(series, title, color, xlabel):
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(series.iloc[:, 0], series.iloc[:, 1], color=color, linewidth=2)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Messages")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)


def plot_bar(series, title, color):
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(series.index.astype(str), series.values, color=color)
    ax.set_title(title)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    st.pyplot(fig, clear_figure=True)
    plt.close(fig)


st.title("WhatsApp Chat Analyzer")
st.caption(
    "Upload an exported WhatsApp chat `.txt` file to explore message trends, active users, links, and emoji usage."
)

with st.sidebar:
    st.header("Upload Chat")
    uploaded_file = st.file_uploader("Choose a WhatsApp export", type=["txt"])
    analyze_clicked = st.button("Analyze chat", use_container_width=True, disabled=uploaded_file is None)

if uploaded_file is not None:
    data, encoding = decode_uploaded_file(uploaded_file)

    if data is None:
        st.error("Could not decode the uploaded file. Please export the chat again as a plain text file.")
        st.stop()

    with st.expander("File preview", expanded=False):
        st.write(f"**File:** {uploaded_file.name}")
        st.write(f"**Encoding detected:** {encoding}")
        st.text_area("Preview", data[:2000], height=220)

    if analyze_clicked or "df" in st.session_state:
        with st.spinner("Processing chat data..."):
            df = preprocessor.preprocess(data)

        if df.empty:
            st.error("No chat messages were parsed. Check that the file is a WhatsApp text export.")
            st.stop()

        st.session_state["df"] = df

    if "df" in st.session_state:
        df = st.session_state["df"]
        users = sorted(
            user for user in df["user"].dropna().unique().tolist() if user not in {"System", "group_notification"}
        )
        user_options = ["Overall", *users]
        selected_user = st.sidebar.selectbox("Filter by user", user_options, index=0)

        st.success(f"Loaded {len(df):,} messages successfully.")

        num_messages, words, num_media_messages, num_links = helper.fetch_stats(selected_user, df)
        render_metric_grid(num_messages, words, num_media_messages, num_links)

        st.subheader("Timeline")
        col1, col2 = st.columns(2)
        with col1:
            timeline = helper.monthly_timeline(selected_user, df)
            if not timeline.empty:
                plot_line(timeline[["time", "message"]], "Monthly Timeline", "seagreen", "Month")
            else:
                st.info("No monthly timeline data available.")

        with col2:
            daily_timeline = helper.daily_timeline(selected_user, df)
            if not daily_timeline.empty:
                plot_line(daily_timeline[["only_date", "message"]], "Daily Timeline", "black", "Date")
            else:
                st.info("No daily timeline data available.")

        st.subheader("Activity Map")
        col1, col2 = st.columns(2)
        with col1:
            busy_day = helper.week_activity_map(selected_user, df)
            if not busy_day.empty:
                plot_bar(busy_day, "Most Busy Day", "purple")
            else:
                st.info("Not enough data for a weekday breakdown.")

        with col2:
            busy_month = helper.month_activity_map(selected_user, df)
            if not busy_month.empty:
                plot_bar(busy_month, "Most Busy Month", "orange")
            else:
                st.info("Not enough data for a month breakdown.")

        st.subheader("Weekly Activity Heatmap")
        user_heatmap = helper.activity_heatmap(selected_user, df)
        if not user_heatmap.empty:
            fig, ax = plt.subplots(figsize=(10, 4))
            sns.heatmap(user_heatmap, ax=ax, cmap="Blues")
            ax.set_xlabel("Hour period")
            ax.set_ylabel("Day")
            ax.set_title("Activity Heatmap")
            fig.tight_layout()
            st.pyplot(fig, clear_figure=True)
            plt.close(fig)
        else:
            st.info("No heatmap data available.")

        if selected_user == "Overall":
            st.subheader("Most Active Users")
            busy_users, busy_percent = helper.most_busy_users(df)
            col1, col2 = st.columns(2)

            with col1:
                if not busy_users.empty:
                    plot_bar(busy_users, "Message Volume by User", "crimson")
                else:
                    st.info("No user activity data available.")

            with col2:
                st.dataframe(busy_percent, use_container_width=True, hide_index=True)

        st.subheader("Word Cloud")
        wordcloud_image = helper.create_wordcloud(selected_user, df)
        if wordcloud_image is not None:
            fig, ax = plt.subplots(figsize=(6, 6))
            ax.imshow(wordcloud_image, interpolation="bilinear")
            ax.axis("off")
            fig.tight_layout()
            st.pyplot(fig, clear_figure=True)
            plt.close(fig)
        else:
            st.info("No word cloud could be generated from the current filter.")

        st.subheader("Most Common Words")
        most_common_df = helper.most_common_words(selected_user, df)
        if not most_common_df.empty:
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.barh(most_common_df[0], most_common_df[1], color="#1f77b4")
            ax.invert_yaxis()
            ax.set_title("Most Common Words")
            fig.tight_layout()
            st.pyplot(fig, clear_figure=True)
            plt.close(fig)
        else:
            st.info("No common words to display for the current filter.")

        st.subheader("Emoji Analysis")
        emoji_df = helper.emoji_helper(selected_user, df)
        if not emoji_df.empty:
            col1, col2 = st.columns(2)
            with col1:
                st.dataframe(emoji_df, use_container_width=True, hide_index=True)
            with col2:
                fig, ax = plt.subplots(figsize=(6, 6))
                ax.pie(emoji_df[1].head(), labels=emoji_df[0].head(), autopct="%0.2f")
                ax.set_title("Top Emojis")
                st.pyplot(fig, clear_figure=True)
                plt.close(fig)
        else:
            st.info("No emojis found in the selected messages.")
else:
    st.info("Upload a WhatsApp chat export to begin.")
