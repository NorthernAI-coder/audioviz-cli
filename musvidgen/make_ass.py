import json
import re
import subprocess
from pathlib import Path

HEADER_RE = re.compile(r"^\s*\[(.+?)\]\s*$")  # [Chorus], [Verse 1], ...
LRC_TAG_RE = re.compile(r"\[(\d{1,3}):(\d{2})(?:\.(\d{1,3}))?\]")

SECTION_MULTIPLIERS = {
    "chorus": 1.25,
    "hook": 1.25,
    "refrain": 1.25,
    "bridge": 1.10,
    "pre-chorus": 1.05,
    "prechorus": 1.05,
    "intro": 0.90,
    "outro": 0.90,
}


class AssgenError(ValueError):
    """Raised when ASS generation fails."""


def ffprobe_duration_seconds(audio_path: Path, ffprobe_binary: str = "ffprobe") -> float:
    try:
        r = subprocess.run(
            [
                ffprobe_binary,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError as exc:
        raise AssgenError("ffprobe not found on PATH") from exc
    except subprocess.CalledProcessError as exc:
        message = (exc.stderr or exc.stdout or "").strip()
        raise AssgenError(f"ffprobe failed for {audio_path}: {message}") from exc

    try:
        return float(r.stdout.strip())
    except ValueError as exc:
        raise AssgenError(
            f"ffprobe returned invalid duration for {audio_path}: {r.stdout.strip()}"
        ) from exc


def sec_to_ass_time(t: float) -> str:
    if t < 0:
        t = 0
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    cs = int(round((t - int(t)) * 100))
    if cs == 100:
        cs = 0
        s += 1
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def normalize(text: str) -> str:
    return text.replace("\r\n", "\n").strip()


def section_key(name: str) -> str:
    n = name.lower()
    # Verse 1 -> verse, Chorus 2 -> chorus
    n = re.sub(r"\d+", "", n).strip()
    return n


def parse_suno_sections(text: str):
    """
    Returns list of (section_name, lines[])
    If no header at top, uses "Lyrics" as first section.
    """
    sections = []
    current_name = "Lyrics"
    current_lines = []

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue  # Leerzeilen ignorieren komplett

        m = HEADER_RE.match(line)
        if m:
            # flush previous
            if current_lines:
                sections.append((current_name, current_lines))
            current_name = m.group(1).strip()
            current_lines = []
            continue

        current_lines.append(line)

    if current_lines:
        sections.append((current_name, current_lines))

    return sections


def parse_lrc_lines(text: str) -> list[tuple[float, str]]:
    entries: list[tuple[float, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        tags = list(LRC_TAG_RE.finditer(line))
        if not tags:
            continue
        lyric = LRC_TAG_RE.sub("", line).strip()
        if not lyric:
            continue
        for tag in tags:
            minutes = int(tag.group(1))
            seconds = int(tag.group(2))
            fraction = tag.group(3)
            frac_seconds = 0.0
            if fraction:
                frac_seconds = int(fraction) / (10 ** len(fraction))
            timestamp = minutes * 60 + seconds + frac_seconds
            entries.append((timestamp, lyric))
    entries.sort(key=lambda item: item[0])
    return entries


def parse_aeneas_map(map_path: Path) -> list[tuple[float, float, str]]:
    try:
        data = json.loads(map_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AssgenError(f"Invalid aeneas map file {map_path}: {exc}") from exc

    fragments = data.get("fragments")
    if not isinstance(fragments, list):
        raise AssgenError(f"Aeneas map file {map_path} has no fragments list")

    results: list[tuple[float, float, str]] = []
    for fragment in fragments:
        if not isinstance(fragment, dict):
            continue
        begin = fragment.get("begin")
        end = fragment.get("end")
        lines = fragment.get("lines") or []
        if begin is None or end is None:
            continue
        try:
            start = float(begin)
            stop = float(end)
        except (TypeError, ValueError) as exc:
            raise AssgenError(
                f"Invalid timing in aeneas map file {map_path}: {begin}-{end}"
            ) from exc
        if not isinstance(lines, list):
            continue
        text_lines = [line.strip() for line in lines if isinstance(line, str) and line.strip()]
        if not text_lines:
            continue
        results.append((start, stop, "\\N".join(text_lines)))

    return results


def build_ass(
    dialogues, font="Arial", font_size=54, margin_l=80, margin_r=80, margin_v=40
):
    # Alignment im Style ist egal, weil wir mit \an5\pos arbeiten (centered)
    return (
        f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2,1,5,{margin_l},{margin_r},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        + "\n".join(dialogues)
        + "\n"
    )


def estimate_line_weight(line: str) -> float:
    # Gewicht nach Länge, aber kurze Zeilen nicht verhungern lassen
    length = max(8, len(line))
    # Bonus für Satzzeichen/Kommas: fühlt sich nach mehr "Sprechzeit" an
    punct_bonus = 1.0 + 0.06 * sum(1 for c in line if c in ",.;:!?")
    return length * punct_bonus


def make_dialogues(
    sections,
    total_duration,
    min_line_sec=1.4,
    section_gap_sec=0.30,
    center_x=960,
    center_y=540,
):
    # Flatten lines with multipliers
    items = []
    for sec_name, lines in sections:
        key = section_key(sec_name)
        mult = 1.0
        for k, v in SECTION_MULTIPLIERS.items():
            if k in key:
                mult = v
                break
        for ln in lines:
            items.append((sec_name, ln, mult))

    if not items:
        return []

    gaps = max(0, len(sections) - 1) * section_gap_sec
    usable = max(0.1, total_duration - gaps)

    weights = [estimate_line_weight(ln) * mult for _, ln, mult in items]
    wsum = sum(weights) or 1.0
    raw = [usable * (w / wsum) for w in weights]

    # Mindestdauer pro Zeile erzwingen, Rest proportional verteilen
    n = len(raw)
    mins_total = min_line_sec * n
    if mins_total > usable:
        min_line_sec = usable / n  # Notfall: alle kürzer

    mins = [min_line_sec] * n
    remaining = usable - sum(mins)

    extras_base = [max(0.0, r - min_line_sec) for r in raw]
    esum = sum(extras_base) or 1.0
    extras = [remaining * (e / esum) for e in extras_base]

    durations = [mins[i] + extras[i] for i in range(n)]

    dialogues = []
    t = 0.0
    current_section = items[0][0]

    for (sec_name, line, _mult), dur in zip(items, durations, strict=True):
        if sec_name != current_section:
            t += section_gap_sec
            current_section = sec_name

        start = t
        end = t + dur
        t = end

        safe = line.replace("{", r"\{").replace("}", r"\}")
        # Centered, wrapped text
        override = rf"{{\an5\pos({center_x},{center_y})}}"
        dialogues.append(
            f"Dialogue: 0,{sec_to_ass_time(start)},{sec_to_ass_time(end)},Default,,0,0,0,,{override}{safe}"
        )

    return dialogues


def make_dialogues_from_lrc(
    entries,
    total_duration,
    center_x=960,
    center_y=540,
    min_line_sec=0.5,
):
    dialogues = []
    if not entries:
        return dialogues

    for idx, (start, line) in enumerate(entries):
        start = max(0.0, start)
        end = total_duration
        if idx + 1 < len(entries):
            end = entries[idx + 1][0]
        if end <= start:
            end = min(total_duration, start + min_line_sec)
        if end <= start:
            continue

        safe = line.replace("{", r"\{").replace("}", r"\}")
        override = rf"{{\an5\pos({center_x},{center_y})}}"
        dialogues.append(
            f"Dialogue: 0,{sec_to_ass_time(start)},{sec_to_ass_time(end)},Default,,0,0,0,,{override}{safe}"
        )

    return dialogues


def make_dialogues_from_fragments(
    fragments,
    total_duration,
    center_x=960,
    center_y=540,
    min_line_sec=0.5,
):
    dialogues = []
    for start, end, line in fragments:
        start = max(0.0, float(start))
        end = min(total_duration, float(end))
        if end <= start:
            end = min(total_duration, start + min_line_sec)
        if end <= start:
            continue

        safe = line.replace("{", r"\{").replace("}", r"\}")
        override = rf"{{\an5\pos({center_x},{center_y})}}"
        dialogues.append(
            f"Dialogue: 0,{sec_to_ass_time(start)},{sec_to_ass_time(end)},Default,,0,0,0,,{override}{safe}"
        )

    return dialogues


def generate_ass(
    audio: Path,
    lyrics: Path,
    output: Path,
    ffprobe_binary: str = "ffprobe",
    map_path: Path | None = None,
    font="Arial",
    font_size=54,
    margin_l=80,
    margin_r=80,
    margin_v=40,
    min_line_sec=1.4,
    section_gap_sec=0.30,
    center_x=960,
    center_y=540,
) -> tuple[float, int, int]:
    if not audio.exists():
        raise AssgenError(f"audio does not exist: {audio}")
    if not lyrics.exists():
        raise AssgenError(f"lyrics text does not exist: {lyrics}")
    if map_path and not map_path.exists():
        raise AssgenError(f"lyrics map does not exist: {map_path}")

    total = ffprobe_duration_seconds(audio, ffprobe_binary=ffprobe_binary)
    if map_path:
        fragments = parse_aeneas_map(map_path)
        dialogues = make_dialogues_from_fragments(
            fragments,
            total_duration=total,
            center_x=center_x,
            center_y=center_y,
        )
        sections_count = 1
    else:
        text = normalize(lyrics.read_text(encoding="utf-8"))
        lrc_entries = parse_lrc_lines(text)
        if lrc_entries:
            dialogues = make_dialogues_from_lrc(
                lrc_entries,
                total_duration=total,
                center_x=center_x,
                center_y=center_y,
            )
            sections_count = 1
        else:
            sections = parse_suno_sections(text)
            dialogues = make_dialogues(
                sections,
                total_duration=total,
                min_line_sec=min_line_sec,
                section_gap_sec=section_gap_sec,
                center_x=center_x,
                center_y=center_y,
            )
            sections_count = len(sections)
    ass = build_ass(
        dialogues,
        font=font,
        font_size=font_size,
        margin_l=margin_l,
        margin_r=margin_r,
        margin_v=margin_v,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(ass, encoding="utf-8")
    return total, sections_count, len(dialogues)


def main(audio="song.wav", suno_lyrics="suno_lyrics.txt", out_ass="lyrics.ass"):
    total, sections_count, lines_count = generate_ass(
        Path(audio),
        Path(suno_lyrics),
        Path(out_ass),
    )
    print(
        f"Wrote {out_ass}: duration={total:.2f}s, sections={sections_count}, lines={lines_count}"
    )


if __name__ == "__main__":
    main()
