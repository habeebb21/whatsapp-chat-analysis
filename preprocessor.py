from datetime import datetime
import re

import pandas as pd

MESSAGE_PATTERN = re.compile(
    r"^(?P<date>\d{1,2}[/-]\d{1,2}[/-]\d{2,4}),?\s+"
    r"(?P<time>\d{1,2}:\d{2}(?:\s?[APap][Mm])?)\s+-\s+"
    r"(?P<message>.*)$"
)


def _parse_datetime(date_part, time_part):
    raw = f"{date_part}, {time_part}".replace("am", "AM").replace("pm", "PM")
    formats = [
        "%m/%d/%y, %I:%M %p",
        "%d/%m/%Y, %I:%M %p",
        "%d/%m/%y, %I:%M %p",
        "%m/%d/%Y, %I:%M %p",
        "%m/%d/%y, %H:%M",
        "%d/%m/%Y, %H:%M",
        "%d/%m/%y, %H:%M",
        "%m/%d/%Y, %H:%M",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue

    return None


def preprocess(data):
    messages = []
    users = []
    dates = []
    is_system_msg = []

    for raw_line in data.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match = MESSAGE_PATTERN.match(line)
        if match:
            dt = _parse_datetime(match.group("date"), match.group("time"))
            if dt is None:
                continue

            message_part = match.group("message").strip()
            colon_index = message_part.find(": ")

            if colon_index > 0:
                user = message_part[:colon_index].strip()
                message_content = message_part[colon_index + 2 :].strip()
                system_msg = False
            else:
                user = "System"
                message_content = message_part
                system_msg = True

            users.append(user)
            dates.append(dt)
            messages.append(message_content)
            is_system_msg.append(system_msg)
            continue

        if messages:
            messages[-1] = f"{messages[-1]}\n{line}"

    if not messages:
        return pd.DataFrame(
            columns=[
                "user",
                "message",
                "date",
                "is_system_msg",
                "only_date",
                "year",
                "month",
                "month_num",
                "day",
                "day_name",
                "hour",
                "minute",
                "period",
            ]
        )

    df = pd.DataFrame(
        {
            "user": users,
            "message": messages,
            "date": dates,
            "is_system_msg": is_system_msg,
        }
    )

    df["only_date"] = df["date"].dt.date
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month_name()
    df["month_num"] = df["date"].dt.month
    df["day"] = df["date"].dt.day
    df["day_name"] = df["date"].dt.day_name()
    df["hour"] = df["date"].dt.hour
    df["minute"] = df["date"].dt.minute
    df["period"] = df["hour"].apply(lambda x: f"{x}-{x + 1}")

    return df
