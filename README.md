# Studio Shorts

Python 3.10+, FFmpeg with libx264, ffprobe. Run from this directory.
No dependencies from pip. No uploads or automatic publication.

1. Optionally enable YouTube Data API v3 in Google Cloud and set YOUTUBE_CHANNEL_ID and YOUTUBE_API_KEY in your environment. Restrict the key to this API. Run `python3 shorts.py catalog` to print up to 50 recent public uploads for the configured channel. This step only retrieves metadata.
2. Place your original MP4 recordings with audio in sources/ named by YouTube ID, e.g. sources/example1234.mp4. For archived footage use your own Studio export. Keep the same time origin as the uploaded video.
3. Run `python3 shorts.py draft` for one 35-second vertical review copy. Use --seconds 25 to change the length. The complete gameplay frame stays visible over a blurred background. Each JSON sidecar records the source and time range. Keep sidecars to avoid repeating footage. Run one process at a time.
4. Review the cut before posting. The heuristic selects the loudest middle third on a five-second grid in the first eligible file. Music or sustained noise can dominate. It does not interpret speech, generate captions or assess narrative quality. Each run rescans the audio. Use normal square-pixel footage.

Run `sh test.sh` for an offline smoke test. To schedule locally after testing, adapt this crontab entry (machine local time, requires persistent storage and ffmpeg on PATH).

    0 18 * * 1,3,5 cd /absolute/path/studio-shorts && python3 shorts.py draft

The scheduled command needs no API credentials. Keep all source videos and credentials outside version control.
