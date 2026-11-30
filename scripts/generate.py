#!/usr/bin/env python3
"""
Pixel Studio GitHub Profile README Generator.
Zero external dependencies (Python 3 standard library only).
Fetches live GitHub data when network/GITHUB_TOKEN is available,
and falls back cleanly to config.json values offline.
"""

import base64
import datetime
import hashlib
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

# ---------------------------------------------------------------------------
# 5x7 Bitmap Pixel Font (guaranteed identical rendering on GitHub camo proxy)
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "*": ["00100", "00100", "11111", "01110", "01010", "10001", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Java": "#b07219",
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "PHP": "#4F5D95",
    "Ruby": "#701516",
    "Swift": "#F05138",
    "Kotlin": "#A97BFF",
    "Dart": "#00B4AB",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Shell": "#89e051",
    "Vue": "#41b883",
    "Svelte": "#ff3e00",
    "Jupyter Notebook": "#DA5B0B",
}


def pixel_text_width(text: str, scale: int = 3, letter_spacing: int = 1) -> int:
    if not text:
        return 0
    return (len(text) * (5 + letter_spacing) - letter_spacing) * scale


def render_pixel_text(
    text: str,
    x: float,
    y: float,
    scale: int = 3,
    fill: str = "#f0f6fc",
    letter_spacing: int = 1,
    align: str = "left",
) -> str:
    text = text.upper()
    total_w = pixel_text_width(text, scale, letter_spacing)
    if align == "center":
        x = x - total_w / 2
    elif align == "right":
        x = x - total_w

    rects = []
    cx = x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row_idx, row in enumerate(glyph):
            col_idx = 0
            while col_idx < len(row):
                if row[col_idx] == "1":
                    run = 1
                    while col_idx + run < len(row) and row[col_idx + run] == "1":
                        run += 1
                    rx = cx + col_idx * scale
                    ry = y + row_idx * scale
                    rects.append(
                        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{run * scale}" height="{scale}" fill="{fill}"/>'
                    )
                    col_idx += run
                else:
                    col_idx += 1
        cx += (5 + letter_spacing) * scale
    return "\n    ".join(rects)


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def wrap_text(text: str, max_chars: int = 34, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and len(" ".join(words)) > len(" ".join(lines)):
        if len(lines[-1]) > max_chars - 3:
            lines[-1] = lines[-1][: max_chars - 3].rstrip() + "..."
        else:
            lines[-1] += "..."
    return lines or ["A project in progress."]


# ---------------------------------------------------------------------------
# GitHub API Fetching (GraphQL + REST with offline fallback)
# ---------------------------------------------------------------------------
def http_json(url: str, headers: dict, payload: dict | None = None) -> dict | list | None:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="ignore")[:300]
        except Exception:
            pass
        print(f"[warn] HTTP {e.code} for {url}: {body}")
        return None
    except Exception as e:
        print(f"[warn] Request failed for {url}: {e}")
        return None


def fetch_avatar_data_uri(url: str) -> str | None:
    if not url:
        return None
    req = urllib.request.Request(url, headers={"User-Agent": "pixel-studio-readme"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "image/png").split(";")[0]
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{ctype};base64,{b64}"
    except Exception:
        return None


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    """Return (current_streak, best_streak) from chronological list of {date, count}."""
    best = 0
    run = 0
    for d in days:
        if d["count"] > 0:
            run += 1
            if run > best:
                best = run
        else:
            run = 0

    current = 0
    for idx, d in enumerate(reversed(days)):
        if d["count"] > 0:
            current += 1
        elif idx == 0:
            # Today might not have commits yet; check yesterday
            continue
        else:
            break
    return current, best


def fetch_public_contributions_fallback(username: str) -> tuple[list[list[dict]], int, int, int] | None:
    """Fallback parser for public GitHub contribution calendar HTML when GraphQL is unavailable."""
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "pixel-studio-readme"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[warn] Public contributions fallback failed: {e}")
        return None

    # Parse <td ... data-date="YYYY-MM-DD" ... data-level="0..4" ...>
    cells = re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="([0-4])"', page
    )
    if not cells:
        return None

    # Try to parse total contributions heading (e.g. "42 contributions in the last year")
    total_match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", page)
    total_year = int(total_match.group(1).replace(",", "")) if total_match else 0

    by_date = {}
    for dt_str, lvl_str in cells:
        lvl = int(lvl_str)
        by_date[dt_str] = {"date": dt_str, "level": lvl, "count": 1 if lvl > 0 else 0}

    sorted_days = [by_date[k] for k in sorted(by_date.keys())]
    cur_s, best_s = compute_streaks(sorted_days)

    # Group into weeks (7 days each)
    weeks = [sorted_days[i : i + 7] for i in range(0, len(sorted_days), 7)]
    return weeks, cur_s, best_s, total_year


def fetch_github_data(config: dict) -> dict:
    username = config["username"]
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    headers = {
        "User-Agent": "pixel-studio-readme",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = {
        "username": username,
        "display_name": config.get("display_name", username.upper()),
        "bio": config.get("bio", "Developer."),
        "followers": 0,
        "repo_count": len(config.get("fallback_projects", [])),
        "total_stars": sum(p.get("stars", 0) for p in config.get("fallback_projects", [])),
        "total_commits": 0,
        "total_prs": 0,
        "current_streak": 0,
        "best_streak": 0,
        "this_year": 0,
        "avatar_data_uri": None,
        "recent_commits": [],
        "languages": list(config.get("fallback_languages", [])),
        "projects": list(config.get("fallback_projects", [])),
        "calendar_weeks": [],
    }

    # 1. Try GraphQL if token is present (gives full contribution calendar, commits, PRs)
    gql_ok = False
    if token:
        full_query = """
        query($login: String!) {
          user(login: $login) {
            name
            bio
            avatarUrl(size: 160)
            followers { totalCount }
            repositories(first: 50, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
              totalCount
              nodes {
                name
                description
                url
                stargazerCount
                pushedAt
                primaryLanguage { name color }
              }
            }
            pullRequests { totalCount }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                    contributionLevel
                  }
                }
              }
            }
          }
        }
        """
        public_query = full_query.replace("restrictedContributionsCount", "")

        gql = http_json(
            "https://api.github.com/graphql",
            {**headers, "Content-Type": "application/json"},
            {"query": full_query, "variables": {"login": username}},
        )
        if isinstance(gql, dict) and gql.get("errors"):
            print(f"[warn] GraphQL full query errors: {gql['errors']}")
            if not gql.get("data", {}).get("user"):
                print("[info] Retrying GraphQL without restrictedContributionsCount...")
                gql = http_json(
                    "https://api.github.com/graphql",
                    {**headers, "Content-Type": "application/json"},
                    {"query": public_query, "variables": {"login": username}},
                )
                if isinstance(gql, dict) and gql.get("errors"):
                    print(f"[warn] GraphQL public query errors: {gql['errors']}")

        if isinstance(gql, dict) and (gql.get("data") or {}).get("user"):
            gql_ok = True
            u = gql["data"]["user"]
            data["followers"] = u["followers"]["totalCount"]
            if u.get("bio") and not config.get("bio"):
                data["bio"] = u["bio"]
            data["avatar_data_uri"] = fetch_avatar_data_uri(u.get("avatarUrl", ""))

            repos = u["repositories"]["nodes"]
            data["repo_count"] = u["repositories"]["totalCount"]
            data["total_stars"] = sum(r["stargazerCount"] for r in repos)
            data["total_prs"] = u["pullRequests"]["totalCount"]

            cc = u["contributionsCollection"]
            data["total_commits"] = (
                cc.get("totalCommitContributions", 0)
                + cc.get("restrictedContributionsCount", 0)
            )
            cal = cc["contributionCalendar"]
            data["this_year"] = cal["totalContributions"]

            level_map = {
                "NONE": 0,
                "FIRST_QUARTILE": 1,
                "SECOND_QUARTILE": 2,
                "THIRD_QUARTILE": 3,
                "FOURTH_QUARTILE": 4,
            }
            all_days = []
            weeks = []
            for w in cal["weeks"]:
                w_days = []
                for d in w["contributionDays"]:
                    item = {
                        "date": d["date"],
                        "count": d["contributionCount"],
                        "level": level_map.get(d["contributionLevel"], 0),
                    }
                    w_days.append(item)
                    all_days.append(item)
                weeks.append(w_days)
            data["calendar_weeks"] = weeks
            cur_s, best_s = compute_streaks(all_days)
            data["current_streak"] = cur_s
            data["best_streak"] = best_s

            langs = []
            projects = []
            for r in repos:
                if r["name"].lower() == username.lower():
                    continue
                pl = r.get("primaryLanguage")
                if pl and pl["name"] not in langs:
                    langs.append(pl["name"])
                projects.append(
                    {
                        "name": r["name"],
                        "description": r.get("description") or "A project in progress.",
                        "stars": r["stargazerCount"],
                        "url": r["url"],
                        "language": pl["name"] if pl else None,
                    }
                )
            if langs:
                data["languages"] = langs[:12]
            if projects:
                data["projects"] = projects[: config.get("max_projects", 4)]

    # 2. Fallback to public REST API + public contributions calendar if GraphQL did not succeed
    if not gql_ok:
        print("[info] Using public REST API fallback...")
        user = http_json(f"https://api.github.com/users/{username}", headers)
        if isinstance(user, dict) and user.get("login"):
            data["followers"] = user.get("followers", 0)
            data["repo_count"] = user.get("public_repos", 0)
            if user.get("bio") and not config.get("bio"):
                data["bio"] = user["bio"]
            data["avatar_data_uri"] = fetch_avatar_data_uri(user.get("avatar_url", ""))

            repos = http_json(
                f"https://api.github.com/users/{username}/repos?sort=updated&per_page=30",
                headers,
            )
            if isinstance(repos, list):
                langs = []
                projects = []
                total_stars = 0
                for r in repos:
                    if r.get("fork"):
                        continue
                    total_stars += r.get("stargazers_count", 0)
                    if r["name"].lower() == username.lower():
                        continue
                    lang = r.get("language")
                    if lang and lang not in langs:
                        langs.append(lang)
                    projects.append(
                        {
                            "name": r["name"],
                            "description": r.get("description") or "A project in progress.",
                            "stars": r.get("stargazers_count", 0),
                            "url": r["html_url"],
                            "language": lang,
                        }
                    )
                data["total_stars"] = total_stars
                if langs:
                    data["languages"] = langs[:12]
                if projects:
                    projects.sort(key=lambda x: x["stars"], reverse=True)
                    data["projects"] = projects[: config.get("max_projects", 4)]

            pr_search = http_json(
                f"https://api.github.com/search/issues?q=author:{username}+type:pr",
                headers,
            )
            if isinstance(pr_search, dict) and "total_count" in pr_search:
                data["total_prs"] = pr_search["total_count"]

        pub_cal = fetch_public_contributions_fallback(username)
        if pub_cal:
            weeks, cur_s, best_s, total_year = pub_cal
            data["calendar_weeks"] = weeks
            data["current_streak"] = cur_s
            data["best_streak"] = best_s
            data["this_year"] = total_year
            if data["total_commits"] == 0:
                data["total_commits"] = total_year

    print(
        f"[info] Stats for @{username}: repos={data['repo_count']}, followers={data['followers']}, "
        f"stars={data['total_stars']}, commits={data['total_commits']}, prs={data['total_prs']}, "
        f"this_year={data['this_year']}, streak={data['current_streak']}d/{data['best_streak']}d, "
        f"langs={len(data['languages'])}, projects={len(data['projects'])}"
    )

    # 3. Fetch recent public commits via Events API (works with or without token)
    events = http_json(
        f"https://api.github.com/users/{username}/events/public?per_page=20", headers
    )
    if isinstance(events, list):
        commits = []
        for ev in events:
            if ev.get("type") == "PushEvent":
                for c in ev.get("payload", {}).get("commits", []):
                    sha = c.get("sha", "")[:7]
                    msg = c.get("message", "").splitlines()[0].strip()
                    if sha and msg:
                        line = f"{sha} {msg}"
                        if len(line) > 32:
                            line = line[:29] + "..."
                        commits.append(line)
                    if len(commits) >= 6:
                        break
            if len(commits) >= 6:
                break
        data["recent_commits"] = commits

    return data


# ---------------------------------------------------------------------------
# SVG Builders
# ---------------------------------------------------------------------------
def build_identicon_rects(seed: str, x0: float, y0: float, size: float, fg: str, bg: str) -> str:
    """Symmetric 5x5 pixel identicon (GitHub / Pixel Invader style)."""
    digest = hashlib.md5(seed.encode("utf-8")).digest()
    cell = size / 5.0
    parts = [f'<rect x="{x0}" y="{y0}" width="{size}" height="{size}" fill="{bg}"/>']
    bit_idx = 0
    for row in range(5):
        for col in range(3):
            byte = digest[bit_idx // 8]
            on = (byte >> (bit_idx % 8)) & 1
            bit_idx += 1
            if on:
                rx = x0 + col * cell
                ry = y0 + row * cell
                parts.append(
                    f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell + 0.4:.1f}" height="{cell + 0.4:.1f}" fill="{fg}"/>'
                )
                mirror_col = 4 - col
                if mirror_col != col:
                    mrx = x0 + mirror_col * cell
                    parts.append(
                        f'<rect x="{mrx:.1f}" y="{ry:.1f}" width="{cell + 0.4:.1f}" height="{cell + 0.4:.1f}" fill="{fg}"/>'
                    )
    return "\n    ".join(parts)


def build_banner_svg(data: dict) -> str:
    W, H = 860, 420
    display_name = data["display_name"][:14]

    # Wallpaper vertical stripes
    stripes = []
    stripe_w = 28
    for i in range(0, W, stripe_w):
        col = "#161d2b" if (i // stripe_w) % 2 == 0 else "#1c2436"
        stripes.append(f'<rect x="{i}" y="0" width="{stripe_w}" height="340" fill="{col}"/>')

    # Wooden floor planks
    planks = [
        '<rect x="0" y="336" width="860" height="8" fill="#4f3726"/>',
        '<rect x="0" y="344" width="860" height="76" fill="#3a281c"/>',
    ]
    for py in (362, 382, 402):
        planks.append(f'<rect x="0" y="{py}" width="860" height="2" fill="#2d1f15"/>')
    for py, offsets in [(344, [110, 310, 520, 710]), (364, [60, 240, 430, 650, 790]), (384, [150, 360, 570, 740])]:
        for ox in offsets:
            planks.append(f'<rect x="{ox}" y="{py}" width="2" height="18" fill="#2d1f15"/>')

    # Books on the 2 right shelves (one book per language)
    langs = data.get("languages", [])
    books_svg = []
    shelf_ys = [166, 234]
    for idx, lang in enumerate(langs[:12]):
        shelf_i = 0 if idx < 6 else 1
        pos_i = idx if idx < 6 else idx - 6
        bx = 674 + pos_i * 22
        bh = 24 + ((idx * 7) % 10)
        by = shelf_ys[shelf_i] - bh
        color = LANG_COLORS.get(lang, "#4ade80")
        books_svg.append(
            f'<g><title>{esc(lang)}</title>'
            f'<rect x="{bx}" y="{by}" width="16" height="{bh}" fill="{color}"/>'
            f'<rect x="{bx + 2}" y="{by + 4}" width="12" height="3" fill="rgba(255,255,255,0.35)"/>'
            f'<rect x="{bx + 13}" y="{by}" width="3" height="{bh}" fill="rgba(0,0,0,0.22)"/>'
            f"</g>"
        )

    # Terminal lines inside monitor
    commits = data.get("recent_commits", [])
    if commits:
        term_lines = ["$ git log --oneline"] + commits[:4]
    else:
        term_lines = [
            "no recent public commits",
            "$ git log --oneline",
            "no recent public commits",
        ]

    # Repeat lines twice for seamless vertical scroll loop
    rendered_lines = []
    line_h = 18
    block_h = len(term_lines) * line_h + 10
    for cycle in range(2):
        for i, line in enumerate(term_lines):
            ly = 128 + cycle * block_h + i * line_h
            color = "#c9d1d9" if line.startswith("$") else "#4ade80"
            rendered_lines.append(
                f'<text x="334" y="{ly}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" '
                f'font-size="11" fill="{color}">{esc(line)}</text>'
            )

    # Framed sign width adapts to username length
    sign_scale = 3 if len(display_name) <= 11 else 2
    name_w = pixel_text_width(display_name, scale=sign_scale, letter_spacing=1)
    sign_w = max(180, name_w + 36)
    sign_x = (W - sign_w) / 2
    sign_text = render_pixel_text(
        display_name,
        x=W / 2,
        y=53 if sign_scale == 3 else 56,
        scale=sign_scale,
        fill="#1a1612",
        align="center",
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <clipPath id="bannerClip">
      <rect x="0" y="0" width="{W}" height="{H}" rx="12"/>
    </clipPath>
    <clipPath id="windowClip">
      <rect x="44" y="54" width="184" height="140"/>
    </clipPath>
    <clipPath id="screenClip">
      <rect x="326" y="114" width="218" height="120"/>
    </clipPath>
  </defs>
  <style>
    @keyframes cloudDrift {{
      0% {{ transform: translateX(-28px); }}
      100% {{ transform: translateX(195px); }}
    }}
    @keyframes termScroll {{
      0% {{ transform: translateY(0px); }}
      100% {{ transform: translateY(-{block_h}px); }}
    }}
    @keyframes steamRise {{
      0% {{ opacity: 0; transform: translateY(4px); }}
      50% {{ opacity: 0.55; transform: translateY(-4px); }}
      100% {{ opacity: 0; transform: translateY(-12px); }}
    }}
    @keyframes catZzz {{
      0% {{ opacity: 0; transform: translate(0px, 0px); }}
      40% {{ opacity: 0.65; }}
      100% {{ opacity: 0; transform: translate(8px, -16px); }}
    }}
    .cloud {{ animation: cloudDrift 22s linear infinite; }}
    .term-scroll {{ animation: termScroll 9s linear infinite; }}
    .steam-1 {{ animation: steamRise 2.6s ease-in-out infinite; }}
    .steam-2 {{ animation: steamRise 2.6s ease-in-out 1.3s infinite; }}
    .zzz-1 {{ animation: catZzz 3.2s ease-out infinite; }}
    .zzz-2 {{ animation: catZzz 3.2s ease-out 1.6s infinite; }}
  </style>

  <g clip-path="url(#bannerClip)">
    <!-- Wallpaper Stripes -->
    {"".join(stripes)}

    <!-- Wooden Floor -->
    {"".join(planks)}

    <!-- Window -->
    <rect x="36" y="46" width="200" height="156" fill="#0d1117"/>
    <g clip-path="url(#windowClip)">
      <!-- Sky -->
      <rect x="44" y="54" width="184" height="140" fill="#77b7f7"/>
      <!-- Pixel Sun -->
      <rect x="174" y="66" width="24" height="32" fill="#facc15"/>
      <rect x="170" y="70" width="32" height="24" fill="#facc15"/>
      <!-- Drifting Pixel Cloud -->
      <g class="cloud">
        <rect x="44" y="70" width="32" height="12" fill="#ffffff"/>
        <rect x="52" y="64" width="20" height="8" fill="#ffffff"/>
      </g>
    </g>
    <!-- Window Mullions -->
    <rect x="132" y="46" width="8" height="156" fill="#0d1117"/>
    <rect x="36" y="122" width="200" height="8" fill="#0d1117"/>
    <!-- Window Sill -->
    <rect x="24" y="202" width="224" height="12" fill="#5e3f28"/>
    <rect x="24" y="210" width="224" height="4" fill="#472f1d"/>

    <!-- Framed Username Sign -->
    <rect x="{sign_x - 4:.1f}" y="38" width="{sign_w + 8:.1f}" height="52" fill="#0d1117"/>
    <rect x="{sign_x:.1f}" y="42" width="{sign_w:.1f}" height="44" fill="#f3ebd4"/>
    {sign_text}

    <!-- Wall Analog Clock -->
    <circle cx="752" cy="64" r="30" fill="#0d1117"/>
    <circle cx="752" cy="64" r="24" fill="#f3ebd4"/>
    <rect x="750" y="62" width="4" height="4" fill="#1a1612"/>
    <line x1="752" y1="64" x2="740" y2="57" stroke="#1a1612" stroke-width="3.5" stroke-linecap="square"/>
    <line x1="752" y1="64" x2="766" y2="55" stroke="#1a1612" stroke-width="3" stroke-linecap="square"/>

    <!-- Right Bookshelves -->
    <rect x="664" y="166" width="172" height="10" fill="#5e3f28"/>
    <rect x="664" y="173" width="172" height="3" fill="#472f1d"/>
    <rect x="664" y="234" width="172" height="10" fill="#5e3f28"/>
    <rect x="664" y="241" width="172" height="3" fill="#472f1d"/>
    {"".join(books_svg)}

    <!-- Potted Plant -->
    <rect x="160" y="232" width="8" height="62" fill="#23a33a"/>
    <rect x="168" y="240" width="26" height="12" fill="#23a33a"/>
    <rect x="134" y="260" width="26" height="12" fill="#23a33a"/>
    <rect x="168" y="264" width="24" height="10" fill="#1d8a30"/>
    <rect x="138" y="294" width="52" height="10" fill="#9c5d37"/>
    <rect x="142" y="304" width="44" height="36" fill="#824b2a"/>

    <!-- Desk -->
    <rect x="274" y="270" width="14" height="70" fill="#523622"/>
    <rect x="588" y="270" width="14" height="70" fill="#523622"/>
    <rect x="256" y="250" width="364" height="20" fill="#6b482e"/>
    <rect x="256" y="264" width="364" height="6" fill="#523622"/>

    <!-- Desk Lamp + Soft Light Cone -->
    <polygon points="274,148 320,148 358,250 242,250" fill="#ffffff" opacity="0.09"/>
    <rect x="292" y="148" width="8" height="102" fill="#3a4252"/>
    <rect x="274" y="130" width="46" height="18" fill="#f2ca52"/>

    <!-- Monitor -->
    <rect x="318" y="106" width="234" height="136" fill="#434c5e"/>
    <rect x="326" y="114" width="218" height="120" fill="#0d1829"/>
    <!-- Monitor Stand -->
    <rect x="376" y="238" width="118" height="6" fill="#667085"/>
    <rect x="404" y="244" width="62" height="6" fill="#434c5e"/>

    <!-- Scrolling Terminal Text -->
    <g clip-path="url(#screenClip)">
      <g class="term-scroll">
        {"".join(rendered_lines)}
      </g>
    </g>

    <!-- Coffee Mug + Steam -->
    <rect x="538" y="218" width="24" height="32" fill="#e6dfd3"/>
    <rect x="562" y="224" width="8" height="16" fill="#e6dfd3"/>
    <rect x="562" y="228" width="4" height="8" fill="#1c2436"/>
    <rect class="steam-1" x="546" y="204" width="4" height="10" fill="#8b949e"/>
    <rect class="steam-2" x="554" y="198" width="4" height="10" fill="#8b949e"/>

    <!-- Pixel Office Chair -->
    <rect x="484" y="226" width="12" height="64" fill="#323945"/>
    <rect x="428" y="278" width="68" height="12" fill="#323945"/>
    <rect x="456" y="290" width="12" height="50" fill="#2a303b"/>

    <!-- Sleeping Orange Pixel Cat -->
    <rect x="664" y="324" width="24" height="8" fill="#d9893b"/>
    <rect x="688" y="312" width="62" height="28" fill="#eb9f4c"/>
    <rect x="698" y="320" width="30" height="4" fill="#c7792b"/>
    <rect x="734" y="298" width="24" height="24" fill="#eb9f4c"/>
    <rect x="734" y="292" width="6" height="6" fill="#eb9f4c"/>
    <rect x="752" y="292" width="6" height="6" fill="#eb9f4c"/>
    <rect x="740" y="298" width="12" height="4" fill="#d9893b"/>
    <text class="zzz-1" x="762" y="286" font-family="ui-monospace,monospace" font-size="11" fill="#8b949e">z</text>
    <text class="zzz-2" x="772" y="274" font-family="ui-monospace,monospace" font-size="13" fill="#8b949e">Z</text>
  </g>
</svg>
'''


def build_about_svg(data: dict, theme: dict) -> str:
    W, H = 860, 210
    header = render_pixel_text("> ABOUT", x=34, y=30, scale=2, fill=theme["accent"])
    meta = f'{data["followers"]} followers · {data["repo_count"]} repositories · ★ {data["total_stars"]} stars'

    if data.get("avatar_data_uri"):
        avatar_block = (
            f'<rect x="706" y="45" width="120" height="120" fill="#f0f6fc"/>'
            f'<rect x="710" y="49" width="112" height="112" fill="#0d1117"/>'
            f'<image href="{data["avatar_data_uri"]}" x="714" y="53" width="104" height="104" preserveAspectRatio="xMidYMid slice"/>'
        )
    else:
        identicon = build_identicon_rects(
            data["username"], x0=716, y0=55, size=100, fg="#a7e89b", bg="#f3f4f6"
        )
        avatar_block = (
            f'<rect x="706" y="45" width="120" height="120" fill="#f0f6fc"/>'
            f'<rect x="710" y="49" width="112" height="112" fill="#0d1117"/>'
            f"{identicon}"
        )

    bio_lines = wrap_text(data["bio"], max_chars=66, max_lines=2)
    bio_svg = "\n  ".join(
        f'<text x="34" y="{118 + i * 20}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" '
        f'font-size="15" fill="#c9d1d9">{esc(line)}</text>'
        for i, line in enumerate(bio_lines)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>
  <g>
    {header}
  </g>
  <text x="34" y="88" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="26" font-weight="800" fill="{theme["text_primary"]}">{esc(data["username"])}</text>
  {bio_svg}
  <text x="34" y="176" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="13" fill="{theme["text_secondary"]}">{esc(meta)}</text>
  {avatar_block}
</svg>
'''


def build_stats_svg(data: dict, theme: dict) -> str:
    W, H = 860, 96
    items = [
        (str(data["total_commits"]), "COMMITS"),
        (str(data["total_prs"]), "PULL REQS"),
        (str(data["total_stars"]), "STARS"),
        (f'{data["best_streak"]}D', "BEST STREAK"),
    ]
    cols = []
    col_w = (W - 68) / 4
    for i, (val, label) in enumerate(items):
        x = 34 + i * col_w
        num_svg = render_pixel_text(val, x=x, y=22, scale=4, fill=theme["text_primary"])
        lbl_svg = render_pixel_text(label, x=x, y=62, scale=2, fill=theme["text_secondary"])
        cols.append(f"<g>{num_svg}{lbl_svg}</g>")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>
  {"".join(cols)}
</svg>
'''


def build_projects_header_svg(theme: dict) -> str:
    W, H = 860, 34
    label = render_pixel_text("> PROJECTS", x=0, y=6, scale=3, fill=theme["accent"])
    line_x = pixel_text_width("> PROJECTS", scale=3) + 18
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <g>{label}</g>
  <line x1="{line_x}" y1="16" x2="{W}" y2="16" stroke="{theme["card_border"]}" stroke-width="1.5" stroke-dasharray="4 6"/>
</svg>
'''


def build_project_card_svg(project: dict, theme: dict) -> str:
    W, H = 422, 144
    icon = build_identicon_rects(
        project["name"], x0=24, y0=32, size=76, fg="#9aa4b2", bg="#3b424c"
    )
    name = project["name"]
    if len(name) > 26:
        name = name[:23] + "..."
    desc_lines = wrap_text(project.get("description", "A project in progress."), max_chars=34, max_lines=2)
    desc_svg = "\n  ".join(
        f'<text x="120" y="{74 + i * 18}" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" '
        f'font-size="13" fill="{theme["text_secondary"]}">{esc(line)}</text>'
        for i, line in enumerate(desc_lines)
    )
    stars_svg = render_pixel_text(f'* {project.get("stars", 0)}', x=120, y=114, scale=2, fill=theme["accent"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <clipPath id="iconClip">
      <rect x="20" y="28" width="84" height="84" rx="8"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>
  <g clip-path="url(#iconClip)">
    <rect x="20" y="28" width="84" height="84" fill="#3b424c"/>
    {icon}
  </g>
  <text x="120" y="50" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="15" font-weight="700" fill="{theme["text_primary"]}">{esc(name)}</text>
  {desc_svg}
  <g>{stars_svg}</g>
</svg>
'''


def build_activity_svg(data: dict, theme: dict) -> str:
    W, H = 860, 260
    header = render_pixel_text("> ACTIVITY", x=34, y=32, scale=2, fill=theme["accent"])

    # Contribution heatmap: last 26 weeks x 7 days
    level_colors = ["#1b222c", "#0e4429", "#006d32", "#26a641", "#39d353"]
    weeks = data.get("calendar_weeks", [])
    if len(weeks) >= 26:
        weeks = weeks[-26:]
    else:
        pad = [[{"level": 0} for _ in range(7)] for _ in range(26 - len(weeks))]
        weeks = pad + weeks

    cells = []
    cell_size = 12
    gap = 4
    start_x = 34
    start_y = 84
    for w_idx, week in enumerate(weeks):
        for d_idx in range(7):
            lvl = week[d_idx]["level"] if d_idx < len(week) else 0
            cx = start_x + w_idx * (cell_size + gap)
            cy = start_y + d_idx * (cell_size + gap)
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell_size}" height="{cell_size}" rx="2" fill="{level_colors[lvl]}"/>'
            )

    stats_x = 504
    cur_label = f'{data["current_streak"]} {"day" if data["current_streak"] == 1 else "days"}'
    best_label = f'{data["best_streak"]} {"day" if data["best_streak"] == 1 else "days"}'
    year_label = str(data["this_year"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>
  <g>{header}</g>
  <g>
    {"".join(cells)}
  </g>
  <text x="{stats_x}" y="94" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="12" letter-spacing="1" fill="{theme["text_secondary"]}">CURRENT STREAK</text>
  <text x="{stats_x}" y="120" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="22" font-weight="800" fill="{theme["text_primary"]}">{esc(cur_label)}</text>

  <text x="{stats_x}" y="152" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="12" letter-spacing="1" fill="{theme["text_secondary"]}">BEST STREAK</text>
  <text x="{stats_x}" y="178" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="22" font-weight="800" fill="{theme["text_primary"]}">{esc(best_label)}</text>

  <text x="{stats_x}" y="210" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="12" letter-spacing="1" fill="{theme["text_secondary"]}">THIS YEAR</text>
  <text x="{stats_x}" y="236" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif" font-size="22" font-weight="800" fill="{theme["text_primary"]}">{esc(year_label)}</text>
</svg>
'''


def build_readme_md(config: dict, projects: list[dict]) -> str:
    links_md = " &nbsp;·&nbsp; ".join(
        f'<a href="{esc(l["url"])}">{esc(l["label"])}</a>' for l in config.get("links", [])
    )

    project_cards = []
    for idx, p in enumerate(projects):
        project_cards.append(
            f'<a href="{esc(p["url"])}"><img src="./assets/project-{idx}.svg" width="49%" alt="{esc(p["name"])}" /></a>'
        )
    projects_grid = "\n  ".join(project_cards)

    return f'''<p align="center">
  <img src="./assets/banner.svg" width="100%" alt="Pixel Studio Banner" />
</p>

<p>
  {esc(config.get("caption", "The monitor scrolls my latest commits; the shelf holds a book for each language I write."))}
</p>

<p>
  {links_md}
</p>

<p align="center">
  <img src="./assets/about.svg" width="100%" alt="About" />
</p>

<p align="center">
  <img src="./assets/stats.svg" width="100%" alt="GitHub Stats" />
</p>

<p align="center">
  <img src="./assets/projects-header.svg" width="100%" alt="Projects" />
</p>

<p align="left">
  {projects_grid}
</p>

<p align="center">
  <img src="./assets/activity.svg" width="100%" alt="Activity" />
</p>
'''


def main() -> None:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    theme = config["theme"]
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    data = fetch_github_data(config)

    (ASSETS_DIR / "banner.svg").write_text(build_banner_svg(data), encoding="utf-8")
    (ASSETS_DIR / "about.svg").write_text(build_about_svg(data, theme), encoding="utf-8")
    (ASSETS_DIR / "stats.svg").write_text(build_stats_svg(data, theme), encoding="utf-8")
    (ASSETS_DIR / "projects-header.svg").write_text(
        build_projects_header_svg(theme), encoding="utf-8"
    )

    # Clean stale project SVGs
    for old in ASSETS_DIR.glob("project-*.svg"):
        old.unlink()

    projects = data["projects"] or config.get("fallback_projects", [])
    for idx, proj in enumerate(projects):
        (ASSETS_DIR / f"project-{idx}.svg").write_text(
            build_project_card_svg(proj, theme), encoding="utf-8"
        )

    (ASSETS_DIR / "activity.svg").write_text(
        build_activity_svg(data, theme), encoding="utf-8"
    )
    README_PATH.write_text(build_readme_md(config, projects), encoding="utf-8")
    print(f"Generated README.md and {len(list(ASSETS_DIR.glob('*.svg')))} SVG assets for @{data['username']}.")


if __name__ == "__main__":
    main()
