"""Bridge service for ComputerCraft playlist playback.

Requires:
  - Python 3.10+
  - yt-dlp
  - ffmpeg in PATH
  - flask

Run:
  python bridge.py

Then in ComputerCraft:
  set playlist.bridge http://<host>:8080
  wget run http://<host>:8080/static/player.lua
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import tempfile
import uuid
from dataclasses import dataclass
from typing import Dict, List

from flask import Flask, Response, jsonify, request, send_file

HOST = os.environ.get("BRIDGE_HOST", "0.0.0.0")
PORT = int(os.environ.get("BRIDGE_PORT", "8080"))
CACHE_DIR = pathlib.Path(os.environ.get("BRIDGE_CACHE", ".cache_tracks"))
CACHE_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, static_folder=".")


@dataclass
class Track:
  id: str
  title: str
  webpage_url: str


PLAYLISTS: Dict[str, Dict] = {}
TRACKS: Dict[str, Track] = {}


def run_cmd(cmd: List[str]) -> subprocess.CompletedProcess:
  return subprocess.run(cmd, capture_output=True, text=True, check=True)


def resolve_playlist(url: str) -> Dict:
  cmd = [
    "yt-dlp",
    "--flat-playlist",
    "--dump-single-json",
    "--no-warnings",
    url,
  ]
  result = run_cmd(cmd)
  data = json.loads(result.stdout)

  playlist_title = data.get("title") or "Untitled playlist"
  entries = data.get("entries") or []

  tracks: List[Track] = []
  for entry in entries:
    webpage_url = entry.get("url") or entry.get("webpage_url")
    if not webpage_url:
      continue
    if not webpage_url.startswith("http"):
      webpage_url = f"https://www.youtube.com/watch?v={webpage_url}"

    track_id = str(uuid.uuid4())
    track = Track(
      id=track_id,
      title=entry.get("title") or "Unknown track",
      webpage_url=webpage_url,
    )
    TRACKS[track.id] = track
    tracks.append(track)

  playlist_id = str(uuid.uuid4())
  payload = {
    "id": playlist_id,
    "title": playlist_title,
    "tracks": [{"id": t.id, "title": t.title} for t in tracks],
  }
  PLAYLISTS[playlist_id] = payload
  return payload


def get_dfpwm_path(track_id: str) -> pathlib.Path:
  return CACHE_DIR / f"{track_id}.dfpwm"


def ensure_transcoded(track: Track) -> pathlib.Path:
  out_path = get_dfpwm_path(track.id)
  if out_path.exists():
    return out_path

  with tempfile.TemporaryDirectory() as tmp:
    raw_audio = pathlib.Path(tmp) / "audio.%(ext)s"
    run_cmd([
      "yt-dlp",
      "-x",
      "--audio-format",
      "wav",
      "-o",
      str(raw_audio),
      track.webpage_url,
    ])

    wav_files = list(pathlib.Path(tmp).glob("audio.*"))
    if not wav_files:
      raise RuntimeError("yt-dlp did not produce audio file")

    wav_path = wav_files[0]
    run_cmd([
      "ffmpeg",
      "-y",
      "-i",
      str(wav_path),
      "-ac",
      "1",
      "-ar",
      "48000",
      "-f",
      "dfpwm",
      str(out_path),
    ])

  return out_path


@app.get("/resolve")
def resolve_route():
  url = request.args.get("url", "").strip()
  if not url:
    return jsonify({"error": "Missing url query parameter"}), 400

  try:
    payload = resolve_playlist(url)
    return jsonify(payload)
  except Exception as exc:  # noqa: BLE001
    return jsonify({"error": str(exc)}), 500


@app.get("/stream/<track_id>")
def stream_route(track_id: str):
  track = TRACKS.get(track_id)
  if not track:
    return jsonify({"error": "Unknown track id"}), 404

  try:
    dfpwm_path = ensure_transcoded(track)
  except Exception as exc:  # noqa: BLE001
    return jsonify({"error": str(exc)}), 500

  return send_file(dfpwm_path, mimetype="application/octet-stream")


@app.get("/health")
def health_route():
  return Response("ok", mimetype="text/plain")


if __name__ == "__main__":
  app.run(host=HOST, port=PORT)
