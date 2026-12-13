"""Generate one review copy per run. No YouTube writes."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess as sp
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CHANNEL = os.environ.get("YOUTUBE_CHANNEL_ID")


def api(endpoint, **params):
    url = "https://www.googleapis.com/youtube/v3/" + endpoint
    req = Request(url + "?" + urlencode(params),
                  headers={"X-Goog-Api-Key": os.environ["YOUTUBE_API_KEY"]})
    with urlopen(req, timeout=30) as response:
        return json.load(response)["items"]


def catalog():
    if not CHANNEL:
        raise SystemExit("Set YOUTUBE_CHANNEL_ID first")
    channel, = api("channels", part="contentDetails", id=CHANNEL)
    playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    for row in api("playlistItems", part="snippet", playlistId=playlist, maxResults=50):
        item = row["snippet"]
        print(item["resourceId"]["videoId"], item["title"])


def duration(path):
    return float(sp.check_output(["ffprobe", "-v", "error", "-show_entries",
                                  "format=duration", "-of", "csv=p=0", path]))


def highlights(path, length):
    # Decode audio once at 1 kHz. Score the middle of each candidate window.
    raw = sp.check_output(["ffmpeg", "-v", "error", "-i", path, "-vn",
                           "-ac", "1", "-ar", "1000", "-f", "u8", "-"])
    levels = [sum((x-128)**2 for x in raw[i:i+1000])
              for i in range(0, len(raw)-999, 1000)]
    scores = []
    for start in range(0, len(levels)-length+1, 5):
        middle = levels[start+length//3:start+2*length//3]
        if max(middle):
            scores.append((sum(middle), start))
    return [s for _, s in sorted(scores, reverse=True)]


def render(path, start, length, dest):
    graph = ("[0:v]split=2[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,"
             "crop=270:480,gblur=sigma=14,eq=brightness=-0.2,scale=1080:1920[bg];"
             "[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
             "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[v]")
    sp.run(["ffmpeg", "-v", "error", "-n", "-ss", str(start), "-i", path,
            "-t", str(length), "-filter_complex", graph, "-map", "[v]", "-map",
            "0:a:0", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-movflags", "+faststart", dest], check=True)


def run(folder, output, length):
    output.mkdir(parents=True, exist_ok=True)
    for path in sorted(folder.glob("*.mp4")):
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", path.stem):
            continue
        history = [json.loads(p.read_text()) for p in output.glob(path.stem+"-*.json")]
        for start in highlights(path, length):
            if any(start < h["end"] and start+length > h["start"] for h in history):
                continue
            base = output / f"{path.stem}-{start}"
            temp = base.with_suffix(".partial.mp4")
            try:
                render(path, start, length, temp)
                if abs(duration(temp)-length) > 0.5:
                    raise ValueError("Unexpected output duration")
                temp.replace(base.with_suffix(".mp4"))
            finally:
                temp.unlink(missing_ok=True)
            data = dict(video_id=path.stem, start=start, end=start+length,
                        source=f"https://youtu.be/{path.stem}?t={start}")
            base.with_suffix(".json").write_text(json.dumps(data, indent=2))
            print(base.with_suffix(".mp4"))
            return
    print("No unused audio highlights found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["catalog", "draft"])
    parser.add_argument("--source", type=Path, default=Path("sources"))
    parser.add_argument("--output", type=Path, default=Path("drafts"))
    parser.add_argument("--seconds", type=int, default=35, choices=range(5, 61), metavar="5-60")
    args = parser.parse_args()
    if args.command == "catalog":
        catalog()
    else:
        run(args.source, args.output, args.seconds)
