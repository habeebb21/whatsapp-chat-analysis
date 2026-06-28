from collections import Counter
from pathlib import Path
import re

import emoji
import pandas as pd
from urlextract import URLExtract
from wordcloud import WordCloud

extract = URLExtract()

DAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

MONTH_ORDER = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def _filtered_df(selected_user, df):
    if selected_user != "Overall":
        df = df[df["user"] == selected_user]
    return df


def fetch_stats(selected_user, df):
    df = _filtered_df(selected_user, df)
    user_df = df[~df["is_system_msg"]] if "is_system_msg" in df.columns else df

    num_messages = user_df.shape[0]

    words = []
    for message in user_df["message"].astype(str):
        words.extend(message.split())

    media_mask = user_df["message"].astype(str).str.contains(r"<Media omitted>", regex=True, na=False)
    num_media_messages = user_df[media_mask].shape[0]

    links = []
    for message in user_df["message"].astype(str):
        links.extend(extract.find_urls(message))

    return num_messages, len(words), num_media_messages, len(links)


def most_busy_users(df):
    x = df["user"].value_counts().head()
    if df.shape[0] == 0:
        return x, pd.DataFrame(columns=["name", "percent"])

    df_percent = round((df["user"].value_counts() / df.shape[0]) * 100, 2).reset_index()
    df_percent.columns = ["name", "percent"]
    return x, df_percent


def create_wordcloud(selected_user, df):
    df = _filtered_df(selected_user, df)
    if "is_system_msg" in df.columns:
        temp = df[(df["user"] != "group_notification") & (~df["is_system_msg"])]
    else:
        temp = df[df["user"] != "group_notification"]

    temp = temp[~temp["message"].astype(str).str.contains(r"<Media omitted>", regex=True, na=False)]
    text = temp["message"].astype(str).str.cat(sep=" ").strip()

    if not text:
        return None

    wc = WordCloud(width=500, height=500, min_font_size=10, background_color="black")
    return wc.generate(text)


def most_common_words(selected_user, df):
    stop_path = Path(__file__).with_name("stop_hinglish.txt")
    stop_words = set(stop_path.read_text(encoding="utf-8").split())

    df = _filtered_df(selected_user, df)
    if "is_system_msg" in df.columns:
        temp = df[(df["user"] != "group_notification") & (~df["is_system_msg"])]
    else:
        temp = df[df["user"] != "group_notification"]

    temp = temp[~temp["message"].astype(str).str.contains(r"<Media omitted>", regex=True, na=False)]

    words = []
    for message in temp["message"].astype(str):
        for word in re.findall(r"[A-Za-z0-9']+", message.lower()):
            if word not in stop_words and len(word) > 1:
                words.append(word)

    return pd.DataFrame(Counter(words).most_common(20))


def emoji_helper(selected_user, df):
    df = _filtered_df(selected_user, df)

    emojis = []
    for message in df["message"].astype(str):
        emojis.extend([c for c in message if c in emoji.EMOJI_DATA])

    return pd.DataFrame(Counter(emojis).most_common(len(Counter(emojis))), columns=[0, 1])


def monthly_timeline(selected_user, df):
    df = _filtered_df(selected_user, df)

    timeline = df.groupby(["year", "month_num", "month"]).count()["message"].reset_index()
    timeline["time"] = timeline["month"] + "-" + timeline["year"].astype(str)
    timeline = timeline.sort_values(["year", "month_num"])
    return timeline


def daily_timeline(selected_user, df):
    df = _filtered_df(selected_user, df)

    return df.groupby("only_date").count()["message"].reset_index().sort_values("only_date")


def week_activity_map(selected_user, df):
    df = _filtered_df(selected_user, df)
    return df["day_name"].value_counts().reindex(DAY_ORDER).dropna()


def month_activity_map(selected_user, df):
    df = _filtered_df(selected_user, df)
    return df["month"].value_counts().reindex(MONTH_ORDER).dropna()


def activity_heatmap(selected_user, df):
    df = _filtered_df(selected_user, df)
    user_heatmap = df.pivot_table(index="day_name", columns="period", values="message", aggfunc="count").fillna(0)
    return user_heatmap.reindex(DAY_ORDER)
