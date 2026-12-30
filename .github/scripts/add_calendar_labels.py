import calendar
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


def decorate(path, weeks, ink):
    raw = path.read_text(encoding="utf-8")
    root = ET.fromstring(raw)

    left, top, width, height = map(
        int, root.attrib["viewBox"].split()
    )

    step = -left

    cells = {
        (int(e.attrib["x"]), int(e.attrib["y"]))
        for e in root
        if (e.get("class") or "").split()[:1] == ["c"]
    }

    offset = min(x for x, y in cells)

    expected = {
        (i * step + offset, d["weekday"] * step + offset)
        for i, week in enumerate(weeks)
        for d in week["contributionDays"]
    }

    if cells != expected:
        raise ValueError(
            "Calendar dates and Snake grid do not match"
        )

    right = left + width
    bottom = top + height

    new_box = (
        f"{left - 30} {top - 18} "
        f"{width + 30} {height + 48}"
    )

    raw = re.sub(
        r'viewBox="[^"]+"',
        f'viewBox="{new_box}"',
        raw,
        count=1
    )

    raw = re.sub(
        r'width="[^"]+"',
        f'width="{width + 30}"',
        raw,
        count=1
    )

    raw = re.sub(
        r'height="[^"]+"',
        f'height="{height + 48}"',
        raw,
        count=1
    )

    labels = [
        f'<g font-family="Arial,sans-serif" '
        f'font-size="13" fill="{ink}">'
    ]

    # Months
    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            _, month, daynum = map(
                int, day["date"].split("-")
            )

            if daynum == 1:
                labels.append(
                    f'<text x="{i * step + offset}" '
                    f'y="{top - 4}">'
                    f'{calendar.month_abbr[month]}'
                    f'</text>'
                )

    # Weekdays
    for row, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        labels.append(
            f'<text x="-8" '
            f'y="{row * step + step / 2 + 4}" '
            f'text-anchor="end">{name}</text>'
        )

    # Legend
    y = bottom + 16
    x = right - 165

    labels.append(
        f'<text x="{offset}" y="{y}">'
        f'Learn how GitHub counts contributions'
        f'</text>'
    )

    labels.append(
        f'<text x="{x - 8}" y="{y}" '
        f'text-anchor="end">Less</text>'
    )

    for i in range(5):
        labels.append(
            f'<rect x="{x + i * 17}" y="{y - 11}" '
            f'width="12" height="12" rx="2" '
            f'fill="var(--c{i})"/>'
        )

    labels.append(
        f'<text x="{x + 90}" y="{y}">More</text></g>'
    )

    result = raw.replace(
        "</svg>",
        "".join(labels) + "</svg>",
        1
    )

    # Validate SVG
    ET.fromstring(result)

    return result


def main():
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            weeks {
              contributionDays {
                date
                weekday
              }
            }
          }
        }
      }
    }
    """

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({
            "query": query,
            "variables": {
                "login": os.environ["GITHUB_REPOSITORY_OWNER"]
            }
        }).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Content-Type": "application/json",
            "User-Agent": "Cold-dev-profile"
        }
    )

    with urllib.request.urlopen(request, timeout=30) as res:
        payload = json.load(res)

    if payload.get("errors"):
        raise RuntimeError(payload["errors"])

    weeks = payload["data"]["user"]["contributionsCollection"][
        "contributionCalendar"
    ]["weeks"]

    files = [
        (Path("assets/contributions.svg"), "#8b949e"),
        (Path("assets/contributions-light.svg"), "#57606a")
    ]

    results = [
        (path, decorate(path, weeks, ink))
        for path, ink in files
    ]

    for path, svg in results:
        path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()