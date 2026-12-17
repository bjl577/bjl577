#!/usr/bin/env python3
"""서울 동작구·경기 광명시 광명로 현재 날씨를 텔레그램으로 보내는 봇.

Open-Meteo API(무료, API 키 불필요)로 현재 기온·체감온도·습도·강수량·날씨코드·풍속을
조회해 텔레그램 sendMessage 로 전송한다. 표준 라이브러리만 사용한다.

환경변수:
    TELEGRAM_BOT_TOKEN  텔레그램 봇 토큰
    TELEGRAM_CHAT_ID    메시지를 받을 채팅 ID
"""

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))

# 동작구청, 광명시 광명로 좌표
LOCATIONS = [
    ("서울 동작구", 37.5124, 126.9393),
    ("경기 광명시 광명로", 37.4462, 126.8464),
]

CURRENT_FIELDS = ",".join(
    [
        "temperature_2m",
        "apparent_temperature",
        "relative_humidity_2m",
        "precipitation",
        "weather_code",
        "wind_speed_10m",
    ]
)

# WMO 날씨 코드 매핑 (Open-Meteo 문서 기준)
WMO_CODES = {
    0: "맑음",
    1: "대체로 맑음",
    2: "구름 조금",
    3: "흐림",
    45: "안개",
    48: "서리 안개",
    51: "약한 이슬비",
    53: "이슬비",
    55: "강한 이슬비",
    56: "약한 어는 이슬비",
    57: "어는 이슬비",
    61: "약한 비",
    63: "비",
    65: "강한 비",
    66: "약한 어는 비",
    67: "어는 비",
    71: "약한 눈",
    73: "눈",
    75: "강한 눈",
    77: "싸락눈",
    80: "약한 소나기",
    81: "소나기",
    82: "강한 소나기",
    85: "약한 눈 소나기",
    86: "강한 눈 소나기",
    95: "뇌우",
    96: "뇌우(약한 우박)",
    99: "뇌우(강한 우박)",
}


def weather_text(code):
    """WMO 날씨 코드를 한글 설명으로 바꾼다."""
    return WMO_CODES.get(code, "알 수 없음(코드 %s)" % code)


def fetch_current(name, latitude, longitude):
    """한 지점의 현재 날씨를 Open-Meteo 에서 가져온다."""
    params = urllib.parse.urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": CURRENT_FIELDS,
            "timezone": "Asia/Seoul",
        }
    )
    url = "https://api.open-meteo.com/v1/forecast?" + params
    request = urllib.request.Request(url, headers={"User-Agent": "weather-bot/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    current = data["current"]
    return {
        "name": name,
        "time": current.get("time", ""),
        "temperature": current.get("temperature_2m"),
        "apparent": current.get("apparent_temperature"),
        "humidity": current.get("relative_humidity_2m"),
        "precipitation": current.get("precipitation"),
        "weather_code": current.get("weather_code"),
        "wind": current.get("wind_speed_10m"),
    }


def build_message(rows, now=None):
    """텔레그램으로 보낼 메시지 본문을 만든다."""
    now = now or datetime.now(KST)
    lines = ["🌤️ 현재 날씨 (%s)" % now.strftime("%Y-%m-%d %H:%M"), ""]
    for row in rows:
        lines.append("📍 %s" % row["name"])
        lines.append(
            "  날씨: %s / 기온: %s°C / 체감: %s°C"
            % (
                weather_text(row["weather_code"]),
                row["temperature"],
                row["apparent"],
            )
        )
        lines.append(
            "  습도: %s%% / 강수량: %smm / 바람: %skm/h"
            % (row["humidity"], row["precipitation"], row["wind"])
        )
        lines.append("")
    return "\n".join(lines).strip()


def send_telegram(token, chat_id, text):
    """텔레그램 sendMessage 로 메시지를 보낸다."""
    payload = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": "true",
        }
    ).encode("utf-8")
    url = "https://api.telegram.org/bot%s/sendMessage" % token
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not result.get("ok"):
        raise RuntimeError("텔레그램 전송 실패: %s" % result)
    return result


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN 과 TELEGRAM_CHAT_ID 환경변수를 설정해야 합니다."
        )

    rows = [fetch_current(name, lat, lon) for name, lat, lon in LOCATIONS]
    message = build_message(rows)
    print(message)
    send_telegram(token, chat_id, message)
    print("전송 완료")


if __name__ == "__main__":
    main()
