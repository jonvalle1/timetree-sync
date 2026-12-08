import re
from pathlib import Path

BASE_URL = "jonvalle1.github.io/timetree-sync"

LABEL_NAMES = {
    1: "Timetree - Emerald Green",
    2: "Timetree - Modern Cyan",
    3: "Timetree - Deep Sky Blue",
    4: "Timetree - Pastel Brown",
    5: "Timetree - Midnight Black",
    6: "Timetree - Apple Red",
    7: "Timetree - French Rose",
    8: "Timetree - Coral Pink",
    9: "Timetree - Bright Orange",
    10: "Timetree - Soft Violet",
}

CLEAN_VTIMEZONES = """BEGIN:VTIMEZONE
TZID:America/Chicago
X-LIC-LOCATION:America/Chicago
BEGIN:DAYLIGHT
TZOFFSETFROM:-0600
TZOFFSETTO:-0500
TZNAME:CDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0500
TZOFFSETTO:-0600
TZNAME:CST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE
BEGIN:VTIMEZONE
TZID:America/Mexico_City
X-LIC-LOCATION:America/Mexico_City
BEGIN:STANDARD
TZOFFSETFROM:-0600
TZOFFSETTO:-0600
TZNAME:CST
DTSTART:19700101T000000
END:STANDARD
END:VTIMEZONE"""

def clean_ics_file(ics_path: Path, cal_name: str) -> None:
    raw = ics_path.read_text(encoding="utf-8")

    color_match = re.search(r"^COLOR:(#[0-9a-fA-F]{6})\r?$", raw, flags=re.MULTILINE)
    cal_color = color_match.group(1).upper() if color_match else "#2ECC87"

    # 1. Remove old VTIMEZONE and VALARM blocks
    raw = re.sub(r"BEGIN:VTIMEZONE.*?END:VTIMEZONE\r?\n?", "", raw, flags=re.DOTALL)
    raw = re.sub(r"BEGIN:VALARM.*?END:VALARM\r?\n?", "", raw, flags=re.DOTALL)

    # 2. Inject Apple-required VCALENDAR headers + clean VTIMEZONEs
    header_block = (
        "PRODID:-//TimeTree Exporter 1.0.0//EN\n"
        "CALSCALE:GREGORIAN\n"
        "METHOD:PUBLISH\n"
        f"X-WR-CALNAME:{cal_name}\n"
        "X-WR-TIMEZONE:America/Chicago\n"
        f"X-APPLE-CALENDAR-COLOR:{cal_color}\n"
        + CLEAN_VTIMEZONES
    )
    raw = raw.replace("PRODID:-//TimeTree Exporter 1.0.0//EN", header_block, 1)

    # 3. Fix all-day DATE values (add ;VALUE=DATE), strip COLOR/RELATED-TO, deduplicate EXDATEs
    lines = raw.splitlines()
    cleaned_lines = []
    seen_exdates = set()

    for line in lines:
        if line == "BEGIN:VEVENT":
            seen_exdates.clear()
            cleaned_lines.append(line)
        elif line.startswith(("COLOR:", "RELATED-TO:")):
            continue
        elif re.match(r"^(DTSTART|DTEND):(\d{8})$", line):
            line = re.sub(r"^(DTSTART|DTEND):(\d{8})$", r"\1;VALUE=DATE:\2", line)
            cleaned_lines.append(line)
        elif line.startswith("EXDATE"):
            if line in seen_exdates:
                continue
            seen_exdates.add(line)
            cleaned_lines.append(line)
        else:
            cleaned_lines.append(line)

    ics_path.write_bytes(("\r\n".join(cleaned_lines) + "\r\n").encode("utf-8"))
    print(f"Cleaned {ics_path} -> {cal_name} ({cal_color})")

def generate_index_html(entries: list[dict]) -> None:
    cards = []
    for item in entries:
        cards.append(f"""
        <div class="card">
          <div class="info">
            <span class="dot" style="background:{item['color']}"></span>
            <div>
              <div class="title">{item['name']}</div>
              <div class="meta">{item['count']} events</div>
            </div>
          </div>
          <div class="actions">
            <a class="btn primary" href="webcal://{BASE_URL}/{item['filename']}">Apple / iOS</a>
            <button class="btn secondary" onclick="copyUrl('https://{BASE_URL}/{item['filename']}', this)">Copy URL</button>
          </div>
        </div>""")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TimeTree Calendar Sync</title>
  <style>
    :root {{ --bg: #f6f7f9; --card: #ffffff; --text: #111827; --muted: #6b7280; --border: #e5e7eb; }}
    @media (prefers-color-scheme: dark) {{
      :root {{ --bg: #0f1115; --card: #181b20; --text: #f3f4f6; --muted: #9ca3af; --border: #2a2f38; }}
    }}
    * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{ margin: 0; padding: 24px 16px 48px; background: var(--bg); color: var(--text); }}
    .container {{ max-width: 560px; margin: 0 auto; }}
    h1 {{ font-size: 1.4rem; margin: 0 0 6px; }}
    p {{ margin: 0 0 20px; color: var(--muted); font-size: 0.95rem; line-height: 1.4; }}
    .card {{ display: flex; align-items: center; justify-content: space-between; gap: 12px;
             background: var(--card); border: 1px solid var(--border); border-radius: 12px;
             padding: 14px 16px; margin-bottom: 10px; }}
    .info {{ display: flex; align-items: center; gap: 12px; }}
    .dot {{ width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0; border: 1px solid rgba(255,255,255,0.2); }}
    .title {{ font-weight: 600; font-size: 1rem; }}
    .meta {{ font-size: 0.82rem; color: var(--muted); }}
    .actions {{ display: flex; gap: 8px; flex-shrink: 0; }}
    .btn {{ text-decoration: none; border: none; border-radius: 8px; padding: 8px 12px;
            font-size: 0.85rem; font-weight: 600; cursor: pointer; }}
    .primary {{ background: #2ecc87; color: #062b1b; }}
    .secondary {{ background: transparent; color: var(--text); border: 1px solid var(--border); }}
  </style>
</head>
<body>
  <div class="container">
    <h1>TimeTree Calendar Sync</h1>
    <p>Open in <strong>Safari</strong> and tap <strong>Apple / iOS</strong> to subscribe, or tap <strong>Copy URL</strong> and add it in iPhone Settings.</p>
    {''.join(cards)}
  </div>
  <script>
    function copyUrl(url, btn) {{
      navigator.clipboard.writeText(url);
      const orig = btn.textContent;
      btn.textContent = 'Copied!';
      setTimeout(() => btn.textContent = orig, 1500);
    }}
  </script>
</body>
</html>"""
    Path("public/index.html").write_text(html, encoding="utf-8")
    print("Generated public/index.html")

if __name__ == "__main__":
    entries = []
    for i in range(1, 11):
        ics_file = Path(f"public/timetree_label_{i}.ics")
        if ics_file.exists():
            name = LABEL_NAMES.get(i, f"Label {i}")
            clean_ics_file(ics_file, name)
            text = ics_file.read_text(encoding="utf-8")
            color_m = re.search(r"^X-APPLE-CALENDAR-COLOR:(#[0-9A-F]{6})", text, flags=re.MULTILINE)
            entries.append({
                "num": i,
                "name": name,
                "filename": ics_file.name,
                "color": color_m.group(1) if color_m else "#2ECC87",
                "count": text.count("BEGIN:VEVENT"),
            })
    generate_index_html(entries)

