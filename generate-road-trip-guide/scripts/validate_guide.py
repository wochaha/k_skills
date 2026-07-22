#!/usr/bin/env python3
"""Validate multimodal travel-guide structure, evidence, storage, and links."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlparse


SECTION_PATTERNS = {
    "preparation": r"准备|行李|Preparation|Packing",
    "warnings": r"禁忌|注意事项|安全|Warnings|Etiquette|Safety",
    "bookings": r"预订|交通方案|机票|高铁|火车|公交|地铁|打车|租车|Booking|Transport|Flight|Rail|Transit|Taxi|Rental",
    "overview": r"概览|总览|Itinerary overview|Route overview|Journey overview|Ordered journey",
    "navigation": r"总路线|每日导航|Navigation|Total route|Daily route",
    "daily_schedule": r"每日.*食.*住.*行.*玩|逐日行程|Daily.*schedule|Day-by-day",
    "budget": r"总预算|费用|Budget|Cost",
    "checklist": r"临行清单|预订.*清单|Pre-departure|Booking checklist",
}

MAP_PROVIDER_RE = re.compile(
    r"google\.com/maps|maps\.app\.goo\.gl|Google Maps|"
    r"ditu\.amap\.com|amap\.com|高德地图|"
    r"map\.baidu\.com|百度地图|map\.qq\.com|腾讯地图",
    flags=re.I,
)
MAP_IMAGE_RE = re.compile(r"地图|路线|导航|map|route|nav", flags=re.I)
TRANSPORT_IMAGE_RE = re.compile(
    r"交通|公交|地铁|车次|航班|订票|时刻|票价|打车|高铁|火车|"
    r"transport|transit|metro|bus|rail|train|flight|fare|booking|taxi",
    flags=re.I,
)
UNAVAILABLE_STAY_RE = re.compile(
    r"本酒店目前不接受预订|当前不可预订|已售罄|无可订房|sold\s*out|unavailable",
    flags=re.I,
)
PRICE_PENDING_RE = re.compile(
    r"pending\s*checkout|pending\s*verification|price\s*pending|待结算|待核价|登录后查看|解锁优惠",
    flags=re.I,
)
TRIP_PROFILE_RE = re.compile(r"<!--\s*trip-profile:\s*(.*?)\s*-->", flags=re.I | re.S)
TRANSPORT_LEG_RE = re.compile(r"<!--\s*transport-leg:\s*(.*?)\s*-->", flags=re.I | re.S)
TRANSPORT_EXEMPT_RE = re.compile(
    r"<!--\s*(?:transport-evidence-exempt|route-map-exempt):\s*(.*?)\s*-->",
    flags=re.I | re.S,
)
RETRIEVAL_DATE_RE = re.compile(
    r"(?:截至|检索|查询|访问|核验|retrieved|checked|accessed)\s*[:：]?\s*"
    r"20\d{2}\s*(?:[-/.年])\s*\d{1,2}\s*(?:[-/.月])\s*\d{1,2}(?:日)?",
    flags=re.I,
)
SOURCE_REGISTER_ID_RE = re.compile(
    r"\b(?:TR|TX|MAP|FLT|RAIL|BUS|METRO|TAXI)-[A-Z0-9][A-Z0-9-]*\b",
    flags=re.I,
)
VALID_TRANSPORT_MODES = {
    "walk",
    "metro",
    "bus",
    "tram",
    "local-rail",
    "taxi",
    "ride-hail",
    "private-transfer",
    "intercity-rail",
    "intercity-bus",
    "flight",
    "ferry",
    "shuttle",
    "self-drive",
}
SCHEDULED_TRANSPORT_MODES = {
    "intercity-rail",
    "intercity-bus",
    "flight",
    "ferry",
    "shuttle",
}
LOCAL_TRANSIT_MODES = {"metro", "bus", "tram", "local-rail"}
ROAD_HIRE_MODES = {"taxi", "ride-hail", "private-transfer"}
PACE_WINDOW_EXEMPT_RE = re.compile(
    r"<!--\s*pace-window-exempt:\s*(.*?)\s*-->", flags=re.I | re.S
)
PACE_TIME_EXEMPT_RE = re.compile(
    r"<!--\s*(?:leisure-time|pace-time)-exempt:\s*(.*?)\s*-->", flags=re.I | re.S
)
FOOD_UGC_DOMESTIC_RE = re.compile(
    r"dianping\.com|meituan\.com|xiaohongshu\.com|mafengwo\.cn|"
    r"大众点评|美团|小红书|马蜂窝|携程社区|Ctrip\s+Community",
    flags=re.I,
)
FOOD_UGC_INTERNATIONAL_RE = re.compile(
    r"google\.(?:com|[a-z.]+)/maps|Google\s+Maps\s+(?:reviews?|评价)|"
    r"tripadvisor\.|yelp\.|thefork\.|opentable\.|"
    r"Tripadvisor|Yelp|TheFork|OpenTable",
    flags=re.I,
)
RATING_RE = re.compile(
    r"(?:评分|rating|score)\s*[:：]?\s*\d+(?:\.\d+)?\s*(?:/\s*(?:5|10))?"
    r"|\d+(?:\.\d+)?\s*(?:/\s*(?:5|10)|分)",
    flags=re.I,
)
REVIEW_COUNT_RE = re.compile(
    r"\d[\d,.]*\s*(?:万|k|K)?\+?\s*(?:条|则|篇|个)?\s*(?:评价|点评|评论|reviews?)"
    r"|(?:评价|点评|评论|reviews?)\s*[:：]?\s*\d[\d,.]*\s*(?:万|k|K)?\+?",
    flags=re.I,
)
DAILY_SECTION_RE = re.compile(
    r"每日.*食.*住.*行.*玩|逐日行程|Daily.*schedule|Day-by-day",
    flags=re.I,
)


def markdown_links(text: str) -> list[str]:
    return re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", text)


def image_sources(text: str) -> list[str]:
    sources = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
    sources += re.findall(r"<img\b[^>]*\bsrc=[\"']([^\"']+)", text, flags=re.I)
    return sources


def has_topic_value(text: str, value: str) -> bool:
    """Accept a plain topic cell or the semantic span emitted by the template."""
    escaped = re.escape(value)
    return bool(
        re.search(
            rf"\|\s*(?:<span\b[^>]*>\s*)?{escaped}"
            rf"(?:\s*</span>)?\s*\|",
            text,
            flags=re.I,
        )
    )


def plain_cell(cell: str) -> str:
    """Return visible table-cell text for topic and time matching."""
    without_comments = re.sub(r"<!--.*?-->", "", cell, flags=re.S)
    without_tags = re.sub(r"<[^>]+>", "", without_comments)
    return re.sub(r"[*_`\s]+", "", without_tags)


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    return [cell.strip() for cell in stripped[1:-1].split("|")]


def daily_section(text: str) -> tuple[str, int]:
    """Return the daily-schedule H2 body and its source-line offset."""
    headings = list(re.finditer(r"^##\s+(.+)$", text, flags=re.M))
    for index, heading in enumerate(headings):
        if not DAILY_SECTION_RE.search(heading.group(1)):
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        line_offset = text[: heading.end()].count("\n") + 1
        return text[heading.end() : end], line_offset
    return "", 0


def parse_trip_profile(text: str) -> tuple[dict[str, str], list[str]]:
    match = TRIP_PROFILE_RE.search(text)
    if not match:
        return {}, [
            "missing trip-profile marker with pace, phase, travelers, transport, "
            "traveler-driving, and vehicles"
        ]
    profile: dict[str, str] = {}
    for part in match.group(1).split(";"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        profile[key.strip().lower()] = value.strip().lower()
    errors: list[str] = []
    required = ("pace", "phase", "travelers", "transport", "traveler-driving", "vehicles")
    missing = [key for key in required if not profile.get(key)]
    if missing:
        errors.append("trip-profile missing fields: " + ", ".join(missing))
    if profile.get("pace") not in {"leisure", "tight"}:
        errors.append("trip-profile pace must be leisure or tight")
    if profile.get("phase") != "touring-only":
        errors.append("trip-profile phase must be touring-only")
    if profile.get("transport") not in {"non-self-drive", "self-drive", "mixed"}:
        errors.append("trip-profile transport must be non-self-drive, self-drive, or mixed")
    if profile.get("traveler-driving") not in {"yes", "no"}:
        errors.append("trip-profile traveler-driving must be yes or no")
    if profile.get("transport") == "non-self-drive" and profile.get("traveler-driving") != "no":
        errors.append("non-self-drive profile must set traveler-driving=no")
    if profile.get("transport") in {"self-drive", "mixed"} and profile.get("traveler-driving") != "yes":
        errors.append("self-drive or mixed profile must set traveler-driving=yes")
    return profile, errors


def positive_profile_int(profile: dict[str, str], key: str) -> int | None:
    value = profile.get(key, "")
    if not re.fullmatch(r"\d+", value):
        return None
    number = int(value)
    return number if number > 0 else None


def nonnegative_profile_int(profile: dict[str, str], key: str) -> int | None:
    value = profile.get(key, "")
    if not re.fullmatch(r"\d+", value):
        return None
    return int(value)


def marker_fields(payload: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for part in payload.split(";"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        fields[key.strip().lower()] = value.strip().lower()
    return fields


def time_range_minutes(label: str) -> tuple[int, int] | None:
    match = re.search(
        r"(?<!\d)(\d{1,2}):(\d{2})\s*[-–—~至]\s*(\d{1,2}):(\d{2})(?!\d)",
        label,
    )
    if not match:
        return None
    start_h, start_m, end_h, end_m = (int(part) for part in match.groups())
    if start_h > 23 or end_h > 23 or start_m > 59 or end_m > 59:
        return None
    return start_h * 60 + start_m, end_h * 60 + end_m


def validate_pace_window(text: str, pace: str) -> tuple[list[str], dict]:
    body, line_offset = daily_section(text)
    if not body or pace != "leisure":
        return [], {"leisure_touring_days_checked": 0, "pace_window_exempt_days": 0}

    errors: list[str] = []
    days: list[dict] = []
    current: dict | None = None
    for local_line, line in enumerate(body.splitlines(), start=1):
        heading = re.match(r"^###\s+(.+)$", line)
        if heading:
            current = {
                "name": heading.group(1).strip(),
                "exempt": False,
                "first_departure": None,
                "hotel_arrivals": [],
            }
            days.append(current)
            continue
        if current is None:
            continue
        exemption = PACE_WINDOW_EXEMPT_RE.search(line)
        if exemption:
            reason = exemption.group(1).strip()
            current["exempt"] = True
            if len(reason) < 12:
                errors.append(
                    f"pace-window exemption reason is too vague: {current['name']}"
                )
            continue
        cells = split_table_row(line)
        if len(cells) < 4:
            continue
        timing = time_range_minutes(plain_cell(cells[0]))
        if timing is None:
            continue
        topic = plain_cell(cells[1])
        row_exempt = PACE_TIME_EXEMPT_RE.search(line)
        if topic == "行" and not TRANSPORT_EXEMPT_RE.search(line):
            if current["first_departure"] is None and not row_exempt:
                current["first_departure"] = (timing[0], line_offset + local_line)
        if topic == "住" and not row_exempt:
            current["hotel_arrivals"].append((timing[0], line_offset + local_line))

    checked = 0
    exempt_days = 0
    for day in days:
        if day["exempt"]:
            exempt_days += 1
            continue
        if day["first_departure"] is not None or day["hotel_arrivals"]:
            checked += 1
        if day["first_departure"] is not None:
            departure, source_line = day["first_departure"]
            if departure < 8 * 60 + 30:
                errors.append(
                    "leisure touring day departs accommodation before 08:30: "
                    f"{day['name']} (line {source_line})"
                )
        for arrival, source_line in day["hotel_arrivals"]:
            if arrival > 23 * 60:
                errors.append(
                    "leisure touring day reaches accommodation after 23:00: "
                    f"{day['name']} (line {source_line})"
                )
    return errors, {
        "leisure_touring_days_checked": checked,
        "pace_window_exempt_days": exempt_days,
    }


def count_food_ugc_evidence(text: str, pattern: re.Pattern[str]) -> int:
    count = 0
    for match in pattern.finditer(text):
        window = text[max(0, match.start() - 240) : min(len(text), match.end() + 360)]
        if RATING_RE.search(window) and REVIEW_COUNT_RE.search(window):
            count += 1
    return count


def validate_daily_travel_rows(text: str, region: str = "auto") -> tuple[list[str], dict]:
    """Require Browser-verified, row-local evidence for every movement."""
    body, line_offset = daily_section(text)
    if not body:
        return ["cannot locate daily schedule section for route-leg validation"], {
            "travel_rows": 0,
            "transport_leg_rows": 0,
            "self_drive_leg_rows": 0,
            "scheduled_transport_leg_rows": 0,
            "transport_evidence_exempt_rows": 0,
            "uncovered_travel_rows": 0,
            "self_drive_days_with_route_maps": 0,
        }

    errors: list[str] = []
    travel_rows = 0
    transport_rows = 0
    self_drive_rows = 0
    scheduled_rows = 0
    exempt_rows = 0
    uncovered_rows = 0
    current_day = "daily section"
    mapped_days: set[str] = set()
    used_evidence_images: dict[str, str] = {}
    used_leg_ids: dict[str, str] = {}

    for local_line, line in enumerate(body.splitlines(), start=1):
        day_heading = re.match(r"^###\s+(.+)$", line)
        if day_heading:
            current_day = day_heading.group(1).strip()
            continue
        cells = split_table_row(line)
        if len(cells) < 4 or plain_cell(cells[1]) != "行":
            continue

        travel_rows += 1
        time_label = plain_cell(cells[0]) or "unknown time"
        row_label = f"{current_day} / {time_label} (line {line_offset + local_line})"
        exemption = TRANSPORT_EXEMPT_RE.search(line)
        if exemption:
            reason = exemption.group(1).strip()
            exempt_rows += 1
            if len(reason) < 8:
                errors.append(f"transport-evidence exemption reason is too vague: {row_label}")
            if re.search(
                r"航班|飞机|火车|高铁|铁路|地铁|公交|巴士|出租|网约|步行|轮渡|接驳|包车|自驾|"
                r"flight|rail|train|metro|bus|taxi|ride-hail|walk|ferry|shuttle|transfer|drive",
                reason,
                flags=re.I,
            ):
                errors.append(
                    "actual movement cannot use transport-evidence exemption: "
                    f"{row_label}"
                )
            if not re.search(
                r"无移动|没有移动|仅办理|安检|取行李|行李提取|柜台|候车|等候|办理|"
                r"no\s+movement|processing|security|baggage|counter|waiting|ticketing",
                reason,
                flags=re.I,
            ):
                errors.append(
                    "transport-evidence exemption must identify processing with no movement: "
                    f"{row_label}"
                )
            continue

        marker = TRANSPORT_LEG_RE.search(line)
        if not marker:
            uncovered_rows += 1
            errors.append(f"movement row lacks transport-leg marker: {row_label}")
            continue

        transport_rows += 1
        fields = marker_fields(marker.group(1))
        leg_id = fields.get("id", "")
        mode = fields.get("mode", "")
        evidence = fields.get("evidence", "")
        browser_verified = fields.get("browser-verified", "")
        marker_missing = [
            key
            for key, value in {
                "id": leg_id,
                "mode": mode,
                "evidence": evidence,
                "browser-verified": browser_verified,
            }.items()
            if not value
        ]
        if marker_missing:
            errors.append(
                f"transport-leg marker missing {', '.join(marker_missing)}: {row_label}"
            )
        if leg_id:
            prior = used_leg_ids.get(leg_id)
            if prior:
                errors.append(
                    f"transport-leg id reused: {leg_id} ({prior}; {row_label})"
                )
            else:
                used_leg_ids[leg_id] = row_label
        if mode not in VALID_TRANSPORT_MODES:
            errors.append(f"unsupported transport mode {mode!r}: {row_label}")
        if browser_verified != "yes":
            errors.append(f"transport leg lacks browser-verified=yes: {row_label}")
        if not re.search(
            r"official|operator|authority|authorized|agency|booking|transit|map|tariff|quote",
            evidence,
            flags=re.I,
        ):
            errors.append(f"transport-leg evidence field lacks a credible source class: {row_label}")

        row_links = markdown_links(line)
        row_images = image_sources(line)
        external_links = [
            url for url in row_links if urlparse(url).scheme in {"http", "https"}
        ]
        has_map_link = any(MAP_PROVIDER_RE.search(url) for url in row_links)
        map_sources = [source for source in row_images if MAP_IMAGE_RE.search(line)]
        details = cells[2]
        cost_cell = plain_cell(cells[3])
        missing: list[str] = []
        if not external_links:
            missing.append("direct external evidence link")
        if not re.search(r"(?:→|->|\bto\b|驶往|前往|返回|至)", line, flags=re.I):
            missing.append("explicit start/end")
        if not re.search(r"门到门|door[- ]to[- ]door", details, flags=re.I):
            missing.append("door-to-door time")
        if not RETRIEVAL_DATE_RE.search(line):
            missing.append("retrieval date")
        if not SOURCE_REGISTER_ID_RE.search(line):
            missing.append("source-register ID")
        if not cost_cell:
            missing.append("party-cost cell")
        if not re.search(r"排程|计划|预留|缓冲|planning|allowance|buffer", line, flags=re.I):
            missing.append("planning allowance")
        if not re.search(r"风险|risk", line, flags=re.I):
            missing.append("connection/route risk")
        if not re.search(r"备选|替代|下一班|恢复|延误|fallback|backup|recovery|delay", line, flags=re.I):
            missing.append("fallback/recovery")
        if mode != "walk" and not row_images:
            missing.append("row-local transport screenshot")
        if leg_id and row_images and not any(leg_id.lower() in source.lower() for source in row_images):
            missing.append("leg-ID-matched screenshot filename")

        if mode == "self-drive":
            self_drive_rows += 1
            if not has_map_link:
                missing.append("map link")
            if not map_sources:
                missing.append("row-local route screenshot")
            if row_images and not any(
                re.search(r"map|route|nav|地图|路线|导航", source, flags=re.I)
                for source in row_images
            ):
                missing.append("navigation screenshot filename")
            if not re.search(r"\d+(?:\.\d+)?\s*(?:km|公里)", details, flags=re.I):
                missing.append("base distance")
            if not re.search(
                r"(?:高德|Google|地图|base|基础)[^|]{0,40}(?:分钟|小时|min|hour)",
                details,
                flags=re.I,
            ):
                missing.append("map base time")
            if re.search(r"未知道路|内部道路", line) and not re.search(
                r"仅终端内部|停车场入口.*不驶离铺装路|酒店车道.*不驶离铺装路",
                line,
            ):
                missing.append("terminal-internal-road limitation or legal-route replacement")
        elif mode in SCHEDULED_TRANSPORT_MODES:
            scheduled_rows += 1
            if not re.search(
                r"(?:车次|航班|班次|船班|服务号|train|flight|service|coach|ferry)"
                r"[^|]{0,40}[A-Z0-9]",
                details,
                flags=re.I,
            ):
                missing.append("exact scheduled service identifier")
            if not re.search(r"official|operator|authority|authorized|agency|booking", evidence, flags=re.I):
                missing.append("official/operator/authorized booking evidence")
            if not re.search(
                r"日期|date|出发|到达|departure|arrival|起飞|降落",
                details,
                flags=re.I,
            ):
                missing.append("visible dated departure/arrival details")
            if row_images and not any(
                re.search(r"service|timetable|booking|flight|rail|train|coach|ferry|shuttle|班次|车次|航班", source, flags=re.I)
                for source in row_images
            ):
                missing.append("service/timetable screenshot filename")
        elif mode in LOCAL_TRANSIT_MODES:
            if not re.search(r"号线|线路|方向|\d+路|line|route|direction", details, flags=re.I):
                missing.append("line/route and direction")
            if "map" not in evidence and "transit" not in evidence:
                missing.append("map/transit-planner evidence")
            if row_images and not any(
                re.search(r"transit|metro|subway|bus|tram|local-rail|route|公交|地铁|乘车", source, flags=re.I)
                for source in row_images
            ):
                missing.append("transit-route screenshot filename")
            if region == "mainland-china" and not re.search(
                r"ditu\.amap\.com|amap\.com|高德地图|高德",
                line,
                flags=re.I,
            ) and not re.search(r"替代|不可用|不可靠|fallback|unavailable|unreliable", line, flags=re.I):
                missing.append("Gaode/Amap transit route or disclosed fallback")
            if region == "international" and not re.search(
                r"google\.(?:com|[a-z.]+)/maps|maps\.app\.goo\.gl|Google Maps",
                line,
                flags=re.I,
            ) and not re.search(r"替代|不可用|不可靠|fallback|unavailable|unreliable", line, flags=re.I):
                missing.append("Google Maps transit route or disclosed fallback")
        elif mode in ROAD_HIRE_MODES:
            if not re.search(
                r"估价|报价|计价|费率|一口价|tariff|quote|estimate|fixed\s+fare",
                details,
                flags=re.I,
            ):
                missing.append("tariff or dated quote")
            if "map" not in evidence:
                missing.append("map routing evidence")
            if row_images and not any(
                re.search(r"route|quote|fare|tariff|taxi|ride|transfer|路线|报价|估价", source, flags=re.I)
                for source in row_images
            ):
                missing.append("route/quote screenshot filename")
        elif mode == "walk":
            if "map" not in evidence:
                missing.append("mapped walking evidence")
            if not re.search(r"\d+(?:\.\d+)?\s*(?:km|公里|m|米)", details, flags=re.I):
                missing.append("walking distance")

        if missing:
            uncovered_rows += 1
            errors.append(f"uncovered travel row ({', '.join(missing)}): {row_label}")
        if mode == "self-drive" and not missing:
            mapped_days.add(current_day)
        for source in row_images:
            prior = used_evidence_images.get(source)
            if prior and prior != row_label:
                errors.append(
                    "transport evidence screenshot reused for distinct rows: "
                    f"{source} ({prior}; {row_label})"
                )
            else:
                used_evidence_images[source] = row_label

    if travel_rows == 0:
        errors.append("daily schedule contains no 行 rows")
    return errors, {
        "travel_rows": travel_rows,
        "transport_leg_rows": transport_rows,
        "self_drive_leg_rows": self_drive_rows,
        "scheduled_transport_leg_rows": scheduled_rows,
        "transport_evidence_exempt_rows": exempt_rows,
        "uncovered_travel_rows": uncovered_rows,
        "self_drive_days_with_route_maps": len(mapped_days),
        # Backward-compatible metric aliases.
        "route_leg_rows": self_drive_rows,
        "route_map_exempt_rows": exempt_rows,
        "driving_days_with_route_maps": len(mapped_days),
    }


def local_path_from_uri(source: str, base: Path) -> Path | None:
    parsed = urlparse(source)
    if parsed.scheme in {"http", "https", "data", "mailto", "tel"} or not parsed.path:
        return None
    if parsed.scheme == "file":
        return Path(unquote(parsed.path))
    path = Path(unquote(parsed.path))
    return path if path.is_absolute() else base / path


def path_is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def validate_trip_workspace(
    trip_root: Path,
    markdown_path: Path,
    pdf_path: Path | None = None,
) -> tuple[list[str], dict, dict]:
    """Validate the per-guide root, manifest, register, and canonical paths."""
    errors: list[str] = []
    root = trip_root.resolve()
    if not root.is_dir():
        return [f"trip root does not exist or is not a directory: {root}"], {}, {}

    for required_dir in ("guide", "research", "qa"):
        if not (root / required_dir).is_dir():
            errors.append(f"trip root missing required directory: {required_dir}/")

    if not path_is_within(markdown_path, root):
        errors.append("canonical Markdown is outside the trip root")
    if pdf_path is not None and not path_is_within(pdf_path, root):
        errors.append("delivery PDF is outside the trip root")

    manifest_path = root / "manifest.json"
    manifest: dict = {}
    if not manifest_path.is_file():
        errors.append("trip root missing manifest.json")
    else:
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise ValueError("manifest root must be an object")
            manifest = loaded
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"invalid manifest.json: {exc}")

    for key in (
        "schema_version",
        "trip_id",
        "title",
        "travel_window",
        "travelers",
        "transport",
        "traveler_driving",
        "vehicles",
        "requested_deliverables",
        "editable_guide",
        "source_register",
        "deliverables",
    ):
        if manifest and key not in manifest:
            errors.append(f"manifest.json missing field: {key}")

    def manifest_local_path(key: str) -> Path | None:
        value = manifest.get(key)
        if not isinstance(value, str) or not value.strip():
            return None
        target = (root / value).resolve()
        if not path_is_within(target, root):
            errors.append(f"manifest path escapes trip root: {key}={value}")
            return None
        return target

    editable = manifest_local_path("editable_guide")
    if editable is not None and editable != markdown_path.resolve():
        errors.append(
            "manifest editable_guide does not match validated Markdown: "
            f"{editable} != {markdown_path.resolve()}"
        )

    source_register = manifest_local_path("source_register")
    if source_register is None:
        fallback_registers = list((root / "research").glob("source-register.*"))
        source_register = fallback_registers[0] if fallback_registers else None
    if source_register is None or not source_register.is_file():
        errors.append("trip root missing research/source-register.md (or manifest equivalent)")
        register_text = ""
    else:
        register_text = source_register.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"Retrieved with Browser|Browser.*核验|浏览器.*核验", register_text, flags=re.I):
            errors.append("source register lacks a Browser-verification field")
        if not re.search(r"\|\s*yes\s*\|", register_text, flags=re.I):
            errors.append("source register contains no Browser-verified source entry")

    budget_workbook = manifest_local_path("budget_workbook")
    if budget_workbook is not None and not budget_workbook.is_file():
        errors.append(f"manifest budget_workbook is missing: {budget_workbook}")

    manifest_deliverables = manifest.get("deliverables", [])
    if manifest and not isinstance(manifest_deliverables, list):
        errors.append("manifest deliverables must be a list")
        manifest_deliverables = []
    resolved_deliverables: list[Path] = []
    for value in manifest_deliverables:
        if not isinstance(value, str) or not value.strip():
            errors.append("manifest deliverables contains an invalid path")
            continue
        target = (root / value).resolve()
        if not path_is_within(target, root):
            errors.append(f"manifest deliverable escapes trip root: {value}")
            continue
        resolved_deliverables.append(target)
    requested_deliverables = manifest.get("requested_deliverables", [])
    if manifest and (
        not isinstance(requested_deliverables, list)
        or "md" not in requested_deliverables
    ):
        errors.append("manifest requested_deliverables must be a list containing md")
    if pdf_path is not None:
        if pdf_path.resolve() not in resolved_deliverables:
            errors.append("validated PDF is not listed in manifest deliverables")
        tmp_dir = root / "tmp"
        if tmp_dir.is_dir() and any(tmp_dir.rglob("*")):
            errors.append("trip-root tmp/ must be empty before final PDF validation")

    return errors, {
        "trip_root": str(root),
        "manifest_path": str(manifest_path),
        "source_register": str(source_register) if source_register else None,
        "manifest_deliverables": len(resolved_deliverables),
    }, manifest


def validate_markdown(
    path: Path,
    *,
    trip_root: Path,
    delivery_pdf: Path | None = None,
    region: str = "auto",
    expected_driving_days: int | None = None,
    expected_route_legs: int | None = None,
    expected_transport_legs: int | None = None,
    expected_self_drive_legs: int | None = None,
    expected_attractions: int | None = None,
    expected_travelers: int | None = None,
    expected_vehicles: int | None = None,
) -> tuple[list[str], dict]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    workspace_errors, workspace_metrics, manifest = validate_trip_workspace(
        trip_root, path, delivery_pdf
    )
    errors.extend(workspace_errors)
    headings = "\n".join(re.findall(r"^#{1,4}\s+(.+)$", text, flags=re.M))
    for name, pattern in SECTION_PATTERNS.items():
        if not re.search(pattern, headings, flags=re.I):
            errors.append(f"missing required section: {name}")

    links = markdown_links(text)
    images = image_sources(text)
    external = [u for u in links if urlparse(u).scheme in {"http", "https"}]
    image_lines = [
        line
        for line in text.splitlines()
        if "![" in line or re.search(r"<img\b", line, flags=re.I)
    ]
    map_images = [
        line
        for line in image_lines
        if re.search(r"地图|路线|导航|map|route|nav", line, flags=re.I)
    ]
    daily_body, _ = daily_section(text)
    pre_daily = text[: text.find(daily_body)] if daily_body else text

    profile, profile_errors = parse_trip_profile(text)
    errors.extend(profile_errors)
    travelers = positive_profile_int(profile, "travelers")
    traveler_driving = profile.get("traveler-driving")
    occupancy = positive_profile_int(profile, "vehicle-occupancy")
    vehicles = nonnegative_profile_int(profile, "vehicles")
    if profile and travelers is None:
        errors.append("trip-profile travelers must be a positive integer")
    if profile and vehicles is None:
        errors.append("trip-profile vehicles must be a non-negative integer")
    if traveler_driving == "no":
        if vehicles != 0:
            errors.append("non-self-drive trip must set vehicles=0")
        if profile.get("vehicle-occupancy"):
            errors.append("non-self-drive trip must omit vehicle-occupancy")
    elif traveler_driving == "yes":
        if occupancy is None:
            errors.append("traveler-driving=yes requires positive vehicle-occupancy")
        if vehicles is None or vehicles <= 0:
            errors.append("traveler-driving=yes requires a positive vehicle count")
    minimum_vehicles = None
    if traveler_driving == "yes" and travelers and occupancy:
        minimum_vehicles = (travelers + occupancy - 1) // occupancy
        if vehicles is not None and vehicles < minimum_vehicles:
            errors.append(
                "trip-profile vehicle count is below the occupancy minimum: "
                f"{vehicles} found, at least {minimum_vehicles} required"
            )
    if expected_travelers is not None and travelers != expected_travelers:
        errors.append(
            "traveler count does not match the trip brief: "
            f"{travelers} found, {expected_travelers} required"
        )
    if expected_vehicles is not None and vehicles != expected_vehicles:
        errors.append(
            "vehicle count does not match the final vehicle plan: "
            f"{vehicles} found, {expected_vehicles} required"
        )
    if manifest:
        if manifest.get("travelers") != travelers:
            errors.append(
                "manifest traveler count does not match trip-profile: "
                f"{manifest.get('travelers')} != {travelers}"
            )
        if manifest.get("transport") != profile.get("transport"):
            errors.append(
                "manifest transport does not match trip-profile: "
                f"{manifest.get('transport')} != {profile.get('transport')}"
            )
        if manifest.get("vehicles") != vehicles:
            errors.append(
                "manifest vehicle count does not match trip-profile: "
                f"{manifest.get('vehicles')} != {vehicles}"
            )
        manifest_driving = manifest.get("traveler_driving")
        expected_manifest_driving = traveler_driving == "yes"
        if manifest_driving is not expected_manifest_driving:
            errors.append(
                "manifest traveler_driving does not match trip-profile: "
                f"{manifest_driving} != {expected_manifest_driving}"
            )
    pace_errors, pace_metrics = validate_pace_window(text, profile.get("pace", ""))
    errors.extend(pace_errors)
    if len(external) < 8:
        errors.append(f"too few external evidence links: {len(external)}")
    if traveler_driving == "yes" and not MAP_PROVIDER_RE.search(text):
        errors.append("missing total/daily map evidence")
    if not re.search(r"\|\s*(主题|Topic)\s*\|", text):
        errors.append("missing Topic column in daily table")
    for value in ("食", "住", "行", "玩"):
        if not has_topic_value(text, value):
            errors.append(f"missing daily topic value: {value}")
    if not re.search(r"(?:\d+人|全队|全组|Party total|Group total)", text, flags=re.I):
        errors.append("missing whole-party/group budget total")
    if not re.search(r"人均|Per-person", text, flags=re.I):
        errors.append("missing per-person budget")
    if len(images) < 3:
        errors.append(f"too few images: {len(images)}")

    if region == "mainland-china":
        if traveler_driving == "yes" and not re.search(r"ditu\.amap\.com|amap\.com|高德地图", text, flags=re.I):
            errors.append("mainland-China guide must contain Gaode/Amap route evidence")
        if not re.search(r"https?://[^)\s]*ctrip\.com|携程", text, flags=re.I):
            errors.append("mainland-China guide must contain Ctrip accommodation evidence")
        food_ugc_count = count_food_ugc_evidence(text, FOOD_UGC_DOMESTIC_RE)
        if food_ugc_count == 0:
            errors.append(
                "mainland-China guide lacks a named dining recommendation with "
                "current major-UGC rating and review-count evidence"
            )
    elif region == "international":
        if not re.search(
            r"airbnb\.|booking\.com|agoda\.com|expedia\.com|hotels\.com|"
            r"trip\.com|ctrip\.com|酒店官网|hotel official|official hotel",
            text,
            flags=re.I,
        ):
            errors.append("international guide lacks a trusted accommodation booking source")
        food_ugc_count = count_food_ugc_evidence(text, FOOD_UGC_INTERNATIONAL_RE)
        if food_ugc_count == 0:
            errors.append(
                "international guide lacks a named dining recommendation with "
                "current major-UGC rating and review-count evidence"
            )
    else:
        food_ugc_count = count_food_ugc_evidence(
            text, re.compile(
                FOOD_UGC_DOMESTIC_RE.pattern + "|" + FOOD_UGC_INTERNATIONAL_RE.pattern,
                flags=re.I,
            )
        )

    if region != "auto":
        accommodation_patterns = {
            "accommodation transport/location access": r"地铁|公交|车站|步行|接驳|打车|出租|区位|transit|metro|bus|station|walking|pickup|taxi|location",
            "accommodation cancellation status": r"取消|不可退|cancellation|non-refundable",
            "accommodation total-price status": r"含税|总价|全程总价|final total|price pending|待核",
        }
        if traveler_driving == "yes":
            accommodation_patterns["accommodation parking/charging status"] = r"停车|充电|parking|charging"
        for label, pattern in accommodation_patterns.items():
            if not re.search(pattern, text, flags=re.I):
                errors.append(f"missing {label}")

        if not RATING_RE.search(pre_daily) or not REVIEW_COUNT_RE.search(pre_daily):
            errors.append(
                "accommodation table lacks a dated rating scale and review count"
            )
        if not re.search(
            r"连锁|独立酒店|民宿|客栈|chain\s+hotel|independent\s+hotel|"
            r"homestay|guesthouse|Airbnb",
            pre_daily,
            flags=re.I,
        ):
            errors.append(
                "accommodation choices lack chain/independent/homestay classification"
            )
        if not re.search(
            r"商圈|城区|市中心|镇中心|住宿集群|餐饮|补给|不偏僻|区位|"
            r"city\s+center|town\s+center|commercial\s+area|service\s+access",
            pre_daily,
            flags=re.I,
        ):
            errors.append(
                "accommodation evidence lacks a location and nearby-service assessment"
            )

        if UNAVAILABLE_STAY_RE.search(text):
            errors.append(
                "selected-stay evidence contains an unavailable/sold-out state; "
                "replace the property and all affected route endpoints"
            )
        if PRICE_PENDING_RE.search(text):
            has_dated_booking_query = bool(
                re.search(
                    r"https?://[^)\s]*(?:hotel|airbnb)[^)\s]*"
                    r"(?:checkin|checkIn|check_in|checkout|checkOut|check_out|date)",
                    text,
                    flags=re.I,
                )
            )
            has_booking_screenshot = bool(
                re.search(r"assets/(?:bookings|booking)/[^)\"']+\.(?:png|jpe?g|webp)", text, flags=re.I)
            )
            has_inventory_scope = bool(
                re.search(r"可订|available|房型|room\s+inventory", text, flags=re.I)
                and re.search(r"\d+\s*(?:间|rooms?)", text, flags=re.I)
                and re.search(r"\d+\s*(?:成人|adults?|位旅客|guests?)", text, flags=re.I)
            )
            if not (has_dated_booking_query and has_booking_screenshot and has_inventory_scope):
                errors.append(
                    "pending accommodation price lacks dated Browser evidence "
                    "showing available inventory, room count, and traveler count"
                )

    route_errors, route_metrics = validate_daily_travel_rows(text, region)
    errors.extend(route_errors)
    if traveler_driving == "no" and route_metrics["self_drive_leg_rows"]:
        errors.append("non-self-drive profile contains a self-drive transport leg")
    if traveler_driving == "yes" and not route_metrics["self_drive_leg_rows"]:
        errors.append("traveler-driving=yes profile contains no self-drive transport leg")

    register_path_value = workspace_metrics.get("source_register")
    if register_path_value and Path(register_path_value).is_file():
        register_text = Path(register_path_value).read_text(encoding="utf-8", errors="replace")
        daily_source_ids = set(SOURCE_REGISTER_ID_RE.findall(daily_body))
        unregistered_ids = sorted(
            source_id for source_id in daily_source_ids if source_id.lower() not in register_text.lower()
        )
        if unregistered_ids:
            errors.append(
                "daily transport rows reference IDs absent from source register: "
                + ", ".join(unregistered_ids)
            )
        for source_id in sorted(daily_source_ids):
            matching_lines = [
                line
                for line in register_text.splitlines()
                if source_id.lower() in line.lower()
            ]
            if not matching_lines:
                continue
            if not any(re.search(r"\|\s*yes\s*\|", line, flags=re.I) for line in matching_lines):
                errors.append(
                    f"source-register entry is not Browser-verified: {source_id}"
                )
            if not any(
                re.search(r"(?:transport|maps?)[/\\][^|]+\.(?:png|jpe?g|webp)", line, flags=re.I)
                for line in matching_lines
            ):
                errors.append(
                    f"source-register entry lacks a local transport capture: {source_id}"
                )

    total_route_images = [
        line
        for line in pre_daily.splitlines()
        if image_sources(line) and MAP_IMAGE_RE.search(line)
    ]
    if traveler_driving == "yes":
        if not total_route_images or not MAP_PROVIDER_RE.search(pre_daily):
            errors.append("self-drive trip is missing total-road link or screenshot before daily schedule")
        if len(total_route_images) > 1 and not re.search(
            r"衔接点|共同节点|seam\s*POI|shared\s+POI", pre_daily, flags=re.I
        ):
            errors.append(
                "multi-panel total road route lacks an explicit shared seam POI and coverage statement"
            )
    elif not re.search(
        r"行程总览|旅程总览|交通腿清单|route-leg manifest|ordered journey|journey overview",
        pre_daily,
        flags=re.I,
    ):
        errors.append("non-self-drive trip lacks an ordered multimodal journey overview")

    if expected_driving_days is not None:
        actual_days = route_metrics["self_drive_days_with_route_maps"]
        if actual_days < expected_driving_days:
            errors.append(
                "too few driving days with row-local route evidence: "
                f"{actual_days} found, {expected_driving_days} required"
            )

    if expected_route_legs is not None:
        actual_legs = route_metrics["self_drive_leg_rows"]
        if actual_legs != expected_route_legs:
            errors.append(
                "mapped self-drive leg count does not match the route-leg manifest: "
                f"{actual_legs} found, {expected_route_legs} required"
            )

    if expected_transport_legs is not None:
        actual_legs = route_metrics["transport_leg_rows"]
        if actual_legs != expected_transport_legs:
            errors.append(
                "transport leg count does not match the route-leg manifest: "
                f"{actual_legs} found, {expected_transport_legs} required"
            )

    if expected_self_drive_legs is not None:
        actual_legs = route_metrics["self_drive_leg_rows"]
        if actual_legs != expected_self_drive_legs:
            errors.append(
                "self-drive leg count does not match the route-leg manifest: "
                f"{actual_legs} found, {expected_self_drive_legs} required"
            )

    if expected_attractions is not None:
        transport_images = [
            line
            for line in image_lines
            if TRANSPORT_IMAGE_RE.search(line) and line not in map_images
        ]
        documentary_images = max(0, len(images) - len(map_images) - len(transport_images))
        required_attraction_images = expected_attractions * 3
        if documentary_images < required_attraction_images:
            errors.append(
                "too few attraction photos: "
                f"{documentary_images} found, {required_attraction_images} required"
            )

    missing_local = []
    escaped_local = []
    for source in images + links:
        local = local_path_from_uri(source, path.parent)
        if local is None:
            continue
        if not path_is_within(local, trip_root):
            escaped_local.append(str(local.resolve()))
        elif not local.exists():
            missing_local.append(str(local))
    if missing_local:
        errors.append("missing local linked files: " + "; ".join(missing_local[:10]))
    if escaped_local:
        errors.append(
            "local links escape the trip root: " + "; ".join(escaped_local[:10])
        )

    metrics = {
        "headings": len(re.findall(r"^#{1,4}\s+", text, flags=re.M)),
        "links": len(links),
        "external_links": len(external),
        "images": len(images),
        "map_images": len(map_images),
        "pace": profile.get("pace"),
        "transport": profile.get("transport"),
        "traveler_driving": traveler_driving,
        "travelers": travelers,
        "vehicle_occupancy_basis": occupancy,
        "vehicles": vehicles,
        "minimum_vehicles": minimum_vehicles,
        "food_ugc_evidence_count": food_ugc_count,
        **workspace_metrics,
        **pace_metrics,
        **route_metrics,
    }
    return errors, metrics


def validate_pdf(path: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    try:
        from pypdf import PdfReader
    except ImportError:
        return ["pypdf is required to validate PDF links"], {}
    reader = PdfReader(str(path))
    uri_links: list[str] = []
    extracted_text: list[str] = []
    for page in reader.pages:
        extracted_text.append(page.extract_text() or "")
        for annotation in page.get("/Annots", []):
            obj = annotation.get_object()
            action = obj.get("/A")
            if obj.get("/Subtype") == "/Link" and action and action.get("/URI"):
                uri_links.append(str(action.get("/URI")))
    if not reader.pages:
        errors.append("PDF has no pages")
    if len(uri_links) < 8:
        errors.append(f"too few clickable PDF URI annotations: {len(uri_links)}")
    if any(not uri.strip() for uri in uri_links):
        errors.append("PDF contains empty URI annotations")
    literal_markdown_pairs = "\n".join(extracted_text).count("**")
    if literal_markdown_pairs:
        errors.append(
            f"PDF contains unrendered Markdown emphasis markers: {literal_markdown_pairs}"
        )
    return errors, {
        "pages": len(reader.pages),
        "pdf_uri_annotations": len(uri_links),
        "unique_pdf_uris": len(set(uri_links)),
        "pdf_literal_markdown_pairs": literal_markdown_pairs,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("markdown", type=Path)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--trip-root", type=Path, required=True)
    parser.add_argument(
        "--region",
        choices=("auto", "mainland-china", "international"),
        default="auto",
    )
    parser.add_argument("--expected-driving-days", type=int)
    parser.add_argument("--expected-route-legs", type=int)
    parser.add_argument("--expected-transport-legs", type=int)
    parser.add_argument("--expected-self-drive-legs", type=int)
    parser.add_argument("--expected-attractions", type=int)
    parser.add_argument("--expected-travelers", type=int)
    parser.add_argument("--expected-vehicles", type=int)
    args = parser.parse_args()
    errors, metrics = validate_markdown(
        args.markdown,
        trip_root=args.trip_root,
        delivery_pdf=args.pdf,
        region=args.region,
        expected_driving_days=args.expected_driving_days,
        expected_route_legs=args.expected_route_legs,
        expected_transport_legs=args.expected_transport_legs,
        expected_self_drive_legs=args.expected_self_drive_legs,
        expected_attractions=args.expected_attractions,
        expected_travelers=args.expected_travelers,
        expected_vehicles=args.expected_vehicles,
    )
    if args.pdf:
        pdf_errors, pdf_metrics = validate_pdf(args.pdf)
        errors.extend(pdf_errors)
        metrics.update(pdf_metrics)
    report = {"ok": not errors, "errors": errors, "metrics": metrics}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
