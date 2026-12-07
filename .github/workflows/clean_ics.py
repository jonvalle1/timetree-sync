import re
from pathlib import Path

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

def clean_ics_file(ics_path: Path) -> None:
    if not ics_path.exists():
        print(f"Skipping {ics_path} (not found)")
        return

    raw = ics_path.read_text(encoding="utf-8")

    # Grab the label's hex color if present so iOS keeps each label color-coded
    color_match = re.search(r"^COLOR:(#[0-9a-fA-F]{6})\r?$", raw, flags=re.MULTILINE)
    cal_color = color_match.group(1).upper() if color_match else "#2ECC87"

    # 1. Replace all exporter VTIMEZONE blocks with clean standard ones
    raw = re.sub(
        r"BEGIN:VTIMEZONE.*?END:VTIMEZONE\r?\n?",
        "",
        raw,
        flags=re.DOTALL,
    )
    raw = raw.replace(
        "PRODID:-//TimeTree Exporter 1.0.0//EN",
        f"PRODID:-//TimeTree Exporter 1.0.0//EN\nX-WR-CALNAME:{ics_path.stem}\nX-APPLE-CALENDAR-COLOR:{cal_color}\n"
        + CLEAN_VTIMEZONES,
        1,
    )

    # 2. Strip per-event COLOR lines and deduplicate EXDATEs per VEVENT
    lines = raw.splitlines()
    cleaned_lines = []
    seen_exdates = set()

    for line in lines:
        if line == "BEGIN:VEVENT":
            seen_exdates.clear()
            cleaned_lines.append(line)
        elif line.startswith("COLOR:"):
            continue
        elif line.startswith("EXDATE"):
            if line in seen_exdates:
                continue
            seen_exdates.add(line)
            cleaned_lines.append(line)
        else:
            cleaned_lines.append(line)

    # 3. Enforce CRLF line endings required by RFC 5545 / iOS
    ics_path.write_bytes(("\r\n".join(cleaned_lines) + "\r\n").encode("utf-8"))
    print(f"Cleaned {ics_path} (color: {cal_color})")

if __name__ == "__main__":
    for i in range(1, 11):
        clean_ics_file(Path(f"timetree_label_{i}.ics"))
