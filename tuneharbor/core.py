"""TuneHarbor core: tools registry, services, quality options, command building,
download runner and the update/installer logic.  No GUI code lives here, so it
can be tested without a screen.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse

IS_WIN = os.name == "nt"

# --------------------------------------------------------------------------
# Folders
# --------------------------------------------------------------------------
if os.environ.get("TUNEHARBOR_HOME"):
    APP_DIR = Path(os.environ["TUNEHARBOR_HOME"]).resolve()
elif getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent.parent
TOOLS_DIR = APP_DIR / "tools"
SETTINGS_FILE = APP_DIR / "settings.json"
DEFAULT_OUT = APP_DIR / "downloads"

UA = "TuneHarbor/1.0 (+https://github.com)"


# --------------------------------------------------------------------------
# Tool registry.  Each tool lives in tools/<id>/ and has a tool.json that the
# user may edit (for example to fix an asset pattern after a project renames
# its release files).
# --------------------------------------------------------------------------
DEFAULT_TOOLS: dict[str, dict] = {
    "ffmpeg": {
        "name": "FFmpeg",
        "used_for": "Converting audio (needed by yt-dlp, scdl, spotDL)",
        "repo": "yt-dlp/FFmpeg-Builds",
        "kind": "ffmpeg",
        "exe_patterns": ["ffmpeg.exe", "ffmpeg"],
        "asset_regex": r"^ffmpeg-master-latest-win64-gpl\.zip$",
    },
    "yt-dlp": {
        "name": "yt-dlp",
        "used_for": "YouTube, Bandcamp, SoundCloud (alternative)",
        "repo": "yt-dlp/yt-dlp",
        "kind": "exe",
        "exe_patterns": ["yt-dlp.exe", "yt-dlp"],
        "asset_regex": r"^yt-dlp\.exe$",
    },
    "scdl": {
        "name": "scdl",
        "used_for": "SoundCloud",
        "repo": "scdl-org/scdl",
        "kind": "pip",
        "pip_name": "scdl",
        "pip_spec": "scdl",
        "scripts": ["scdl"],
        "exe_patterns": ["scdl.exe", "scdl"],
    },
    "spotdl": {
        "name": "spotDL",
        "used_for": "Spotify (matches audio from YouTube Music)",
        "repo": "spotdl/spotify-downloader",
        "kind": "pip",
        "pip_name": "spotdl",
        "pip_spec": "spotdl",
        "scripts": ["spotdl"],
        "exe_patterns": ["spotdl.exe", "spotdl"],
    },
    "tidal-dl": {
        "name": "tidal-dl",
        "used_for": "Tidal",
        "repo": "yaronzz/Tidal-Media-Downloader",
        "kind": "pip",
        "pip_name": "tidal-dl",
        "pip_spec": "tidal-dl",
        "scripts": ["tidal-dl"],
        "exe_patterns": ["tidal-dl.exe", "tidal-dl"],
        "note": "First use needs a Tidal login: use 'Open console' on the Tools tab.",
    },
    "musicdl": {
        "name": "musicdl",
        "used_for": "Audius and extra sources (experimental)",
        "repo": "RealHumanBeing123/musicDLfork",
        "kind": "pip",
        "pip_name": "musicdl",
        "pip_spec": "https://github.com/RealHumanBeing123/musicDLfork/archive/refs/heads/main.zip",
        # Remove any musicdl (e.g. the original one from PyPI) first, then install YOUR fork.
        "pip_steps": [
            ["uninstall", "-y", "musicdl"],
            ["install", "--upgrade", "--no-cache-dir",
             "https://github.com/RealHumanBeing123/musicDLfork/archive/refs/heads/main.zip"],
        ],
        "expect_origin": "RealHumanBeing123/musicDLfork",
        "track": "commit",
        "branch": "main",
        "scripts": ["musicdl"],
        "exe_patterns": ["musicdl.exe", "musicdl"],
        "clients": {
            "soundcloud": "SoundCloudMusicClient",
            "spotify": "SpotifyMusicClient",
            "deezer": "DeezerMusicClient",
            "tidal": "TIDALMusicClient",
            "qobuz": "QobuzMusicClient",
            "apple": "AppleMusicClient",
            "audius": "AudiusMusicClient",
            "netease": "NeteaseMusicClient",
            "qq": "QQMusicClient",
            "kugou": "KugouMusicClient",
            "kuwo": "KuwoMusicClient",
            "joox": "JooxMusicClient",
            "ccmixter": "CCMixterMusicClient",
        },
        "note": "Installed from your fork (RealHumanBeing123/musicDLfork, with the Audius fix). "
                "Client names can be edited in tools/musicdl/tool.json.",
    },
    "hiro": {
        "name": "Hiro",
        "used_for": "Apple Music (standalone, no wrapper needed)",
        "repo": "SyngUp/Hiro",
        "kind": "pip",
        "pip_name": "hiro",
        "pip_spec": "git+https://github.com/SyngUp/Hiro.git",
        "pip_steps": [
            ["install", "--upgrade", "https://github.com/SyngUp/Kotone/archive/HEAD.zip"],
            ["install", "--upgrade", "--no-deps", "https://github.com/SyngUp/Hiro/archive/HEAD.zip"],
            ["install", "--upgrade", "cryptography>=41.0", "httpx[http2]>=0.27", "loguru>=0.7"],
        ],
        "pip_fallback_steps": [["install", "--upgrade", "git+https://github.com/SyngUp/Hiro.git"]],
        "track": "commit",
        "branch": "HEAD",
        "scripts": ["hiro"],
        "exe_patterns": ["hiro.exe", "hiro"],
        "login": True,
        "note": "Needs an Apple Music subscription. Sign in once: select Hiro and press "
                "'Open console (log in)'. Signing in registers this PC as a device on your "
                "Apple account (accounts have a limited number of device slots).",
    },
    "lucidadl": {
        "name": "lucidadl",
        "used_for": "Amazon Music (no Amazon login needed)",
        "repo": "Jude-A/lucidadl",
        "kind": "pip",
        "pip_name": "lucidadl",
        "pip_spec": "lucidadl",
        "scripts": ["lucida", "lucidadl"],
        "exe_patterns": ["lucida.exe", "lucidadl.exe", "lucida"],
        "setup": True,
        "note": "Works through the lucida.to website, so no Amazon login is needed. Run the "
                "one-time setup first: select lucidadl and press 'Open console (set up)'. "
                "It can break when lucida.to changes; updating the tool usually fixes it.",
    },
    "beatportdl": {
        "name": "BeatportDL",
        "used_for": "Beatport and Beatsource (needs a Beatport/Beatsource streaming plan)",
        "repo": "unspok3n/beatportdl",
        "kind": "exe",
        "exe_patterns": ["beatportdl*windows*amd64*.exe", "beatportdl*windows*.exe", "beatportdl*.exe"],
        "asset_regex": r"(?i)beatportdl.*windows.*(amd64|x64|x86_64)",
        "avoid_regex": r"(?i)\.(sha256|sig|txt|md5)$|arm",
        "note": "Needs a Beatport (or Beatsource) streaming plan; FLAC needs the Professional plan. "
                "Log in once: select BeatportDL and press 'Open console (log in / set up)', answer "
                "the questions it asks (username, password, folder, quality) and close the window. "
                "You type the password into BeatportDL itself; TuneHarbor never sees it. BeatportDL "
                "keeps it in its own config file in this tool's folder.",
    },
    "gytmdl": {
        "name": "gytmdl (YouTube Music)",
        "used_for": "YouTube Music, with proper tags, covers and lyrics",
        "repo": "glomatico/gytmdl",
        "kind": "pip",
        "pip_name": "gytmdl",
        "pip_spec": "gytmdl",
        "scripts": ["gytmdl"],
        "exe_patterns": ["gytmdl.exe", "gytmdl"],
        "note": "Works without an account for 128 kbps. For 256 kbps (needs YouTube Premium) put a "
                "Netscape-format cookies.txt exported from your browser into this tool's folder "
                "(tools\\gytmdl\\cookies.txt). The file stays on your PC; YouTube cookies expire fast, "
                "so export it fresh.",
    },
    "recordpool-dl": {
        "name": "Record pool downloader",
        "used_for": "BPM Supreme, DJCity, Beatjunkies (your RecordPoolDLfork; uses Microsoft Edge)",
        "repo": "RealHumanBeing123/RecordPoolDLfork",
        "kind": "pip",
        "pip_name": "recordpool-dl",
        "pip_spec": "https://github.com/RealHumanBeing123/RecordPoolDLfork/archive/refs/heads/main.zip",
        "pip_steps": [
            ["install", "--upgrade", "--no-deps", "--no-cache-dir",
             "https://github.com/RealHumanBeing123/RecordPoolDLfork/archive/refs/heads/main.zip"],
            ["install", "--upgrade", "selenium>=4.10"],
        ],
        "pip_fallback_steps": [
            ["install", "--upgrade", "--no-deps", "git+https://github.com/RealHumanBeing123/RecordPoolDLfork.git"],
            ["install", "--upgrade", "selenium>=4.10"],
        ],
        "expect_origin": "RealHumanBeing123/RecordPoolDLfork",
        "track": "commit",
        "branch": "main",
        "scripts": ["bpmsupreme-dl"],
        "exe_patterns": ["bpmsupreme-dl.exe", "bpmsupreme-dl"],
        "console_args": ["login", "--profile", "{profile}"],
        "note": "Needs your own BPM Supreme / DJCity / Beatjunkies subscription and Microsoft Edge "
                "(already on Windows). Log in once: select this tool and press 'Open console (log in / "
                "set up)'; Edge opens one tab per pool, log in, then close it. The first run also "
                "downloads Edge's driver.",
    },
    "apple-music-downloader": {
        "name": "Apple Music Downloader",
        "used_for": "Apple Music (alternative; needs its separate 'wrapper')",
        "repo": "zhaarey/apple-music-downloader",
        "kind": "exe",
        "exe_patterns": ["amdl_windows_amd64.exe", "amdl*.exe", "apple-music-downloader*.exe"],
        "asset_regex": r"^amdl_windows_amd64\.exe$",
        "note": "Needs the project's own 'wrapper' running (a separate tool, not Hiro). "
                "Hiro is the easier Apple Music option. Run once to create config.yaml.",
    },
    "deemix-remastered": {
        "name": "Deemix Remastered",
        "used_for": "Deezer (opens the app; it has no command line)",
        "repo": "DRAZY/deemix-remastered",
        "kind": "gui",
        "exe_patterns": ["*deemix*.exe"],
        "asset_regex": r"(?i)portable.*\.exe$",
        "avoid_regex": r"(?i)arm64",
    },
    "bandcamp-downloader": {
        "name": "BandcampDownloader",
        "used_for": "Bandcamp (opens the app; yt-dlp is the automatic option)",
        "repo": "Otiel/BandcampDownloader",
        "kind": "gui",
        "exe_patterns": ["BandcampDownloader.exe", "*bandcamp*.exe"],
        "asset_regex": r"(?i)^(?!.*(setup|install)).*\.zip$",
    },
    "qobuz-downloader-x": {
        "name": "QobuzDownloaderX",
        "used_for": "Qobuz (opens the app; it has no command line)",
        "repo": "ImAiiR/QobuzDownloaderX",
        "kind": "gui",
        "exe_patterns": ["QobuzDownloaderX*.exe", "*qobuz*.exe"],
        "asset_regex": r"(?i)^(?!.*(setup|install)).*\.zip$",
    },
}

EXCLUDE_EXE = ("unins", "vc_redist", "vcredist", "crashpad", "update.exe", "squirrel")


class ToolError(Exception):
    def __init__(self, msg: str, open_url: str | None = None):
        super().__init__(msg)
        self.open_url = open_url


def load_tools() -> dict[str, dict]:
    """Merge built-in defaults with each tools/<id>/tool.json (user edits win)."""
    tools: dict[str, dict] = {}
    for tid, d in DEFAULT_TOOLS.items():
        folder = TOOLS_DIR / tid
        folder.mkdir(parents=True, exist_ok=True)
        cfg_path = folder / "tool.json"
        merged = dict(d)
        if cfg_path.exists():
            try:
                merged.update(json.loads(cfg_path.read_text(encoding="utf-8")))
            except Exception:
                pass
        else:
            try:
                cfg_path.write_text(json.dumps(d, indent=2), encoding="utf-8")
            except OSError:
                pass
        if tid == "musicdl":
            _force_fork(merged, d, cfg_path)
            # New built-in client names appear even in an older tool.json (your own edits still win).
            merged["clients"] = {**d.get("clients", {}), **merged.get("clients", {})}
        merged["id"] = tid
        merged["dir"] = str(folder)
        tools[tid] = merged
    return tools


def _force_fork(merged: dict, defaults: dict, cfg_path: Path) -> None:
    """If an old tool.json still points musicdl at the original project, switch to the fork."""
    want = defaults["expect_origin"].lower()
    spec = str(merged.get("pip_spec", "")).lower()
    steps = json.dumps(merged.get("pip_steps", "")).lower()
    if merged.get("repo", "").lower() == want and want in spec and (want in steps or not steps.strip('"')):
        return
    for k in ("repo", "pip_spec", "pip_steps", "expect_origin", "track", "branch", "note"):
        merged[k] = defaults[k]
    try:
        cfg_path.write_text(json.dumps({**json.loads(cfg_path.read_text(encoding="utf-8")),
                                        **{k: defaults[k] for k in ("repo", "pip_spec", "pip_steps",
                                           "expect_origin", "track", "branch", "note")}}, indent=2),
                            encoding="utf-8")
    except Exception:
        pass


def installed_origin(tool: dict) -> str:
    """Where the pip package inside this tool's venv was installed from (URL), or ''."""
    vpy = _venv_bin(tool) / ("python.exe" if IS_WIN else "python")
    if not vpy.exists():
        return ""
    code = ("import importlib.metadata as m,sys\n"
            "try:\n d=m.distribution(sys.argv[1]);t=d.read_text('direct_url.json') or ''\n"
            "except Exception: t=''\n"
            "print(t)")
    try:
        r = subprocess.run([str(vpy), "-I", "-c", code, tool.get("pip_name", "")],
                           capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout.strip() or "{}").get("url", "")
    except Exception:
        return ""


# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
DEFAULT_SETTINGS = {
    "theme": "dark",
    "output_dir": str(DEFAULT_OUT),
    "engines": {},            # service -> engine id (user override)
    "cookies_browser": "",    # for yt-dlp --cookies-from-browser
    "scdl_auth_token": "",
    "auto_check_updates": True,
}


def load_settings() -> dict:
    s = dict(DEFAULT_SETTINGS)
    try:
        s.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return s


def save_settings(s: dict) -> None:
    try:
        SETTINGS_FILE.write_text(json.dumps(s, indent=2), encoding="utf-8")
    except OSError:
        pass


# --------------------------------------------------------------------------
# Services, engines and quality choices
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Service:
    id: str
    name: str
    domains: tuple[str, ...]
    engines: tuple[str, ...]      # first one is the default


SERVICES: dict[str, Service] = {s.id: s for s in [
    Service("youtubemusic", "YouTube Music", ("music.youtube.com",), ("gytmdl", "yt-dlp")),
    Service("youtube", "YouTube", ("youtube.com", "youtu.be", "youtube-nocookie.com"), ("yt-dlp",)),
    Service("soundcloud", "SoundCloud", ("soundcloud.com", "snd.sc"), ("scdl", "yt-dlp", "musicdl")),
    Service("spotify", "Spotify", ("spotify.com", "spotify.link"), ("spotdl", "musicdl")),
    Service("deezer", "Deezer", ("deezer.com", "deezer.page.link", "dzr.page.link"),
            ("deemix-remastered", "musicdl")),
    Service("tidal", "Tidal", ("tidal.com",), ("tidal-dl", "musicdl")),
    Service("bandcamp", "Bandcamp", ("bandcamp.com",), ("yt-dlp", "bandcamp-downloader")),
    Service("qobuz", "Qobuz", ("qobuz.com",), ("qobuz-downloader-x", "musicdl")),
    Service("audius", "Audius", ("audius.co",), ("musicdl",)),
    Service("apple", "Apple Music", ("music.apple.com", "itunes.apple.com"),
            ("hiro", "apple-music-downloader", "musicdl")),
    Service("amazon", "Amazon Music", ("music.amazon.*",), ("lucidadl",)),
    Service("beatport", "Beatport / Beatsource", ("beatport.com", "beatsource.com"), ("beatportdl",)),
    Service("netease", "NetEase Cloud Music", ("music.163.com", "163cn.tv"), ("musicdl",)),
    Service("qq", "QQ Music", ("y.qq.com", "i.y.qq.com"), ("musicdl",)),
    Service("kugou", "Kugou", ("kugou.com",), ("musicdl",)),
    Service("kuwo", "Kuwo", ("kuwo.cn",), ("musicdl",)),
    Service("joox", "JOOX", ("joox.com",), ("musicdl",)),
    Service("ccmixter", "ccMixter", ("ccmixter.org",), ("musicdl",)),
    Service("mixcloud", "Mixcloud", ("mixcloud.com",), ("yt-dlp",)),
    Service("audiomack", "Audiomack", ("audiomack.com",), ("yt-dlp",)),
    Service("jiosaavn", "JioSaavn", ("jiosaavn.com", "saavn.com"), ("yt-dlp",)),
    Service("jamendo", "Jamendo", ("jamendo.com",), ("yt-dlp",)),
    Service("bilibili", "Bilibili", ("bilibili.com", "b23.tv"), ("yt-dlp",)),
    Service("hearthis", "HearThis.at", ("hearthis.at",), ("yt-dlp",)),
    Service("bandlab", "BandLab", ("bandlab.com",), ("yt-dlp",)),
    Service("reverbnation", "ReverbNation", ("reverbnation.com",), ("yt-dlp",)),
    Service("zingmp3", "Zing MP3", ("zingmp3.vn",), ("yt-dlp",)),
    Service("ximalaya", "Ximalaya", ("ximalaya.com",), ("yt-dlp",)),
    Service("bpmsupreme", "BPM Supreme", ("bpmsupreme.com",), ("recordpool-dl",)),
    Service("djcity", "DJCity", ("djcity.com",), ("recordpool-dl",)),
    Service("beatjunkies", "Beatjunkies", ("beatjunkies.com",), ("recordpool-dl",)),
]}

ENGINE_LABELS = {
    "yt-dlp": "yt-dlp",
    "scdl": "scdl",
    "spotdl": "spotDL",
    "tidal-dl": "tidal-dl",
    "musicdl": "musicdl (experimental)",
    "hiro": "Hiro",
    "apple-music-downloader": "Apple Music Downloader",
    "deemix-remastered": "Deemix Remastered (opens app)",
    "bandcamp-downloader": "BandcampDownloader (opens app)",
    "qobuz-downloader-x": "QobuzDownloaderX (opens app)",
    "lucidadl": "lucidadl",
    "beatportdl": "BeatportDL",
    "gytmdl": "gytmdl (tagged)",
    "recordpool-dl": "Record pool downloader (Edge)",
}
GUI_ENGINES = {"deemix-remastered", "bandcamp-downloader", "qobuz-downloader-x"}
# Engines that need ffmpeg to be present
NEEDS_FFMPEG = {"yt-dlp", "scdl", "spotdl"}


def detect_service(url: str) -> Optional[str]:
    try:
        host = (urlparse(url.strip()).hostname or "").lower()
    except ValueError:
        return None
    for sid, svc in SERVICES.items():
        for d in svc.domains:
            if d.endswith(".*"):                      # e.g. music.amazon.* (any country)
                if host.startswith(d[:-1]):
                    return sid
            elif host == d or host.endswith("." + d):
                return sid
    return None


URL_RE = re.compile(r"https?://[^\s<>\"']+")


def extract_urls(text: str) -> list[str]:
    seen, out = set(), []
    for m in URL_RE.findall(text or ""):
        u = m.rstrip(").,;]")
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


Q = tuple[str, str]  # (id, label)


def qualities_for(engine: str, service: str) -> list[Q]:
    if engine == "yt-dlp":
        q: list[Q] = [
            ("best", "Best available – original audio, no re-encode"),
            ("mp3-320", "MP3 320 kbps"),
            ("mp3-256", "MP3 256 kbps"),
            ("mp3-192", "MP3 192 kbps"),
            ("mp3-128", "MP3 128 kbps"),
            ("m4a", "M4A (AAC) – best"),
            ("opus", "Opus – best"),
            ("flac", "FLAC (converted – only truly lossless if the source is)"),
            ("wav", "WAV (converted)"),
        ]
        if service == "youtube":
            q += [
                ("video-best", "Video – best quality (MP4)"),
                ("video-1080", "Video – up to 1080p (MP4)"),
                ("video-720", "Video – up to 720p (MP4)"),
            ]
        return q
    if engine == "scdl":
        return [
            ("default", "Best SoundCloud serves (original file if offered, else stream)"),
            ("opus", "Prefer Opus streams"),
            ("mp3", "MP3 only"),
            ("flac", "Original → FLAC (only if the original is lossless)"),
            ("only-original", "Only tracks that have an original file"),
        ]
    if engine == "spotdl":
        return [
            ("mp3-auto", "MP3 – automatic bitrate"),
            ("mp3-320", "MP3 320 kbps"),
            ("mp3-256", "MP3 256 kbps"),
            ("mp3-192", "MP3 192 kbps"),
            ("mp3-128", "MP3 128 kbps"),
            ("m4a", "M4A (AAC)"),
            ("opus", "Opus"),
            ("flac", "FLAC (converted from the matched source)"),
            ("wav", "WAV (converted)"),
        ]
    if engine == "tidal-dl":
        return [
            ("HiFi", "HiFi – FLAC 16-bit / 44.1 kHz (lossless)"),
            ("Master", "Master – up to 24-bit (needs HiFi Plus)"),
            ("High", "High – AAC 320 kbps"),
            ("Normal", "Normal – AAC 96 kbps"),
        ]
    if engine == "hiro":
        return [
            ("alac", "ALAC lossless (default)"),
            ("hi-res", "Hi-Res lossless"),
            ("atmos", "Dolby Atmos"),
            ("ac3", "AC-3 (Dolby Digital)"),
            ("aac", "AAC"),
            ("auto", "Automatic – best the track offers"),
        ]
    if engine == "apple-music-downloader":
        return [
            ("alac", "ALAC lossless – up to 192 kHz"),
            ("alac-96", "ALAC lossless – up to 96 kHz"),
            ("alac-48", "ALAC lossless – up to 48 kHz"),
            ("alac-44", "ALAC lossless – up to 44.1 kHz"),
            ("atmos", "Dolby Atmos"),
            ("aac", "AAC"),
            ("aac-lc", "AAC-LC"),
        ]
    if engine == "musicdl":
        return [("best", "Whatever musicdl picks for this source")]
    if engine == "recordpool-dl":
        return [("pages-1", "This page only"), ("pages-2", "2 pages"), ("pages-3", "3 pages"),
                ("pages-5", "5 pages"), ("pages-10", "10 pages")]
    if engine == "gytmdl":
        return [
            ("251", "Opus 128 kbps"),
            ("140", "AAC 128 kbps (M4A)"),
            ("774", "Opus 256 kbps (Premium + cookies.txt)"),
            ("141", "AAC 256 kbps (Premium + cookies.txt)"),
        ]
    if engine == "beatportdl":
        return [
            ("lossless", "Lossless – FLAC 44.1 kHz (Professional plan)"),
            ("high", "AAC 256 kbps (Professional plan)"),
            ("medium", "AAC 128 kbps (Advanced plan)"),
            ("medium-hls", "AAC 128 kbps, HLS (Essential plan; needs ffmpeg)"),
        ]
    if engine == "lucidadl":
        return [
            ("original", "Best available – original file (usually FLAC)"),
            ("flac", "FLAC"),
            ("mp3-320", "MP3 320 kbps"),
            ("mp3-256", "MP3 256 kbps"),
            ("mp3-192", "MP3 192 kbps"),
            ("m4a", "M4A (AAC) 256 kbps"),
            ("opus", "Opus"),
            ("wav", "WAV"),
        ]
    if engine == "deemix-remastered":
        return [("app", "Choose in the app (MP3 128 / 320, FLAC)")]
    if engine == "bandcamp-downloader":
        return [("app", "Choose in the app (Bandcamp serves MP3 for free streams)")]
    if engine == "qobuz-downloader-x":
        return [("app", "Choose in the app (MP3 320, FLAC 16-bit up to 24-bit/192 kHz)")]
    return [("best", "Best available")]


def short_quality(engine: str, service: str, qid: str) -> str:
    """Compact quality label for the queue table."""
    if engine in GUI_ENGINES:
        return "Set in app"
    opts = qualities_for(engine, service)
    heads = [label.split(" – ")[0] for _, label in opts]
    for (i, label), head in zip(opts, heads):
        if i == qid:
            return head if heads.count(head) == 1 else label
    return qid


def quality_note(engine: str, service: str) -> str:
    notes = {
        "scdl": "scdl can only fetch what SoundCloud serves: usually ~128 kbps for free accounts and "
                "256 kbps AAC with Go+, or the uploader's original file when downloads are enabled. "
                "Set a SoundCloud auth token in Settings for Go+ quality.",
        "spotdl": "spotDL takes the audio from YouTube Music (about 128 kbps, 256 kbps with YT Music "
                  "Premium). Higher bitrates here only re-encode that source.",
        "yt-dlp": "Quality is whatever the site offers; the MP3/FLAC options re-encode it. "
                  "Bandcamp's free streams are MP3 128 kbps.",
        "tidal-dl": "Needs a paid Tidal plan and a one-time login (Tools tab → Open console).",
        "hiro": "Needs an Apple Music subscription. Sign in once (Tools tab → Hiro → Open console "
                "(log in)). Works on its own, with no wrapper.",
        "apple-music-downloader": "Needs an Apple Music subscription and the project's separate "
                                  "'wrapper' running. Hiro is the easier option.",
        "lucidadl": "No Amazon login needed: lucidadl fetches through the lucida.to website. Do the "
                    "one-time setup first (Tools tab → lucidadl → Open console (set up)). What you "
                    "get depends on what that service currently offers, and it can break when "
                    "lucida.to changes.",
        "gytmdl": "Takes tags, square covers and lyrics from YouTube Music. 128 kbps needs no account; "
                  "the 256 kbps options need YouTube Premium and a cookies.txt file in "
                  "tools\\gytmdl (see the tool's note). Needs ffmpeg.",
        "beatportdl": "Needs a Beatport or Beatsource streaming plan; what you can pick depends on "
                      "the plan (FLAC and 256 kbps need Professional). Log in once (Tools tab → "
                      "BeatportDL → Open console (log in / set up)). Works with track, release, "
                      "playlist, chart, label and artist links.",
        "recordpool-dl": "Opens Microsoft Edge with its own profile (so you log in once) and downloads "
                         "the files on the record pool list page you paste (a filtered list, new "
                         "releases...). The quality box is how many pages to go through; the file "
                         "format is whatever the pool serves. DJCity rates each track 4 stars "
                         "because it requires a rating before download. Needs your own subscription.",
        "musicdl": "Experimental: for NetEase, QQ, Kugou, Kuwo, JOOX and ccMixter paste PLAYLIST "
                   "links (Kugou: .../special/single/<id>.html). Only what each site gives for free "
                   "is downloaded; VIP-only tracks fail. Client names may differ between versions.",
    }
    if engine in GUI_ENGINES:
        return ("This tool has no command line, so TuneHarbor opens its window and copies your "
                "links to the clipboard. Paste them there and pick the quality in that app.")
    return notes.get(engine, "")


# --------------------------------------------------------------------------
# Locating tools
# --------------------------------------------------------------------------
def _venv_dir(tool: dict) -> Path:
    return Path(tool["dir"]) / "venv"


def _venv_bin(tool: dict) -> Path:
    return _venv_dir(tool) / ("Scripts" if IS_WIN else "bin")


def _walk_limited(root: Path, depth: int = 3):
    root_depth = len(root.parts)
    for dirpath, dirnames, filenames in os.walk(root):
        p = Path(dirpath)
        if len(p.parts) - root_depth >= depth:
            dirnames[:] = []
        dirnames[:] = [d for d in dirnames if d.lower() not in ("previous", "venv", "__pycache__")]
        for f in filenames:
            yield p / f


def find_executable(tool: dict) -> Optional[Path]:
    folder = Path(tool["dir"])
    if tool["kind"] == "pip":
        for s in tool.get("scripts", []):
            for name in ([s + ".exe"] if IS_WIN else [s]):
                p = _venv_bin(tool) / name
                if p.exists():
                    return p
    pats = [p.lower() for p in tool.get("exe_patterns", [])]
    best: Optional[tuple] = None
    for f in _walk_limited(folder):
        low = f.name.lower()
        if low.startswith(EXCLUDE_EXE):
            continue
        for rank, pat in enumerate(pats):
            if fnmatch.fnmatch(low, pat):
                key = (rank, len(f.parts), -f.stat().st_mtime)
                if best is None or key < best[0]:
                    best = (key, f)
                break
    return best[1] if best else None


def ffmpeg_dir() -> Optional[Path]:
    tools = load_tools()
    exe = find_executable(tools["ffmpeg"])
    if exe:
        return exe.parent
    w = shutil.which("ffmpeg")
    return Path(w).parent if w else None


def installed_version(tool: dict) -> str:
    folder = Path(tool["dir"])
    vf = folder / "version.txt"
    exe = find_executable(tool)
    if exe is None:
        return ""
    if vf.exists():
        try:
            return vf.read_text(encoding="utf-8").strip() or "unknown"
        except OSError:
            pass
    return "unknown (added by hand)"


# --------------------------------------------------------------------------
# Command building
# --------------------------------------------------------------------------
@dataclass
class Item:
    url: str
    service: str
    engine: str
    quality: str
    status: str = "Queued"
    progress: int = 0
    message: str = ""


@dataclass
class Plan:
    argv: list[str]
    cwd: str
    env: dict[str, str] = field(default_factory=dict)
    gui: bool = False


def _q(path: str) -> str:
    return str(Path(path))


def build_plan(item: Item, st: dict, tools: dict[str, dict], out_dir: str) -> Plan:
    tool = tools[item.engine]
    exe = find_executable(tool)
    if exe is None:
        raise ToolError(f"{tool['name']} is not installed (Tools tab → Install).")
    out_dir = str(Path(out_dir))
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    env: dict[str, str] = {}
    ff = ffmpeg_dir()
    if ff:
        env["PATH"] = str(ff) + os.pathsep + os.environ.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["NO_COLOR"] = "1"
    qid, url, svc = item.quality, item.url, item.service
    e = item.engine

    if e == "yt-dlp":
        a = [str(exe), "--newline", "-P", out_dir, "-o",
             "%(playlist_title|.)s/%(artist,uploader|)s - %(title)s.%(ext)s",
             "--embed-metadata", "--ignore-errors"]
        if ff:
            a += ["--ffmpeg-location", str(ff)]
        if st.get("cookies_browser"):
            a += ["--cookies-from-browser", st["cookies_browser"]]
        if qid.startswith("video"):
            a += ["--merge-output-format", "mp4", "--embed-thumbnail"]
            if qid == "video-best":
                a += ["-S", "vcodec:h264,res,acodec:m4a"]
            else:
                h = qid.split("-")[1]
                a += ["-S", f"res:{h},vcodec:h264,acodec:m4a"]
        else:
            a += ["-x"]
            if qid == "best":
                a += ["--audio-format", "best", "--embed-thumbnail"]
            elif qid.startswith("mp3-"):
                a += ["--audio-format", "mp3", "--audio-quality", qid.split("-")[1] + "K",
                      "--embed-thumbnail"]
            elif qid == "wav":
                a += ["--audio-format", "wav"]
            else:  # m4a / opus / flac
                a += ["--audio-format", qid, "--audio-quality", "0", "--embed-thumbnail"]
        a.append(url)
        return Plan(a, out_dir, env)

    if e == "scdl":
        a = [str(exe), "-l", url, "--path", out_dir, "-c", "--original-art", "--hide-progress"]
        a += {"opus": ["--opus"], "mp3": ["--onlymp3"], "flac": ["--flac"],
              "only-original": ["--only-original"]}.get(qid, [])
        if st.get("scdl_auth_token"):
            a += ["--auth-token", st["scdl_auth_token"]]
        return Plan(a, out_dir, env)

    if e == "spotdl":
        fmt, br = "mp3", "auto"
        if qid.startswith("mp3-"):
            br = "auto" if qid == "mp3-auto" else qid.split("-")[1] + "k"
        elif qid in ("m4a", "opus", "flac", "wav"):
            fmt = qid
            br = "auto" if fmt in ("m4a", "opus") else "disable"
        a = [str(exe), "download", url, "--format", fmt, "--bitrate", br,
             "--output", str(Path(out_dir) / "{artists} - {title}.{output-ext}")]
        if ff:
            a += ["--ffmpeg", str(ff / ("ffmpeg.exe" if IS_WIN else "ffmpeg"))]
        return Plan(a, out_dir, env)

    if e == "tidal-dl":
        a = [str(exe), "-o", out_dir, "-q", qid, "-l", url]
        return Plan(a, out_dir, env)

    if e == "hiro":
        state, session = hiro_state_dir(tool), hiro_state_dir(tool) / "session.json"
        if not session.exists():
            raise ToolError("Hiro isn't signed in yet: Tools tab → select Hiro → 'Open console (log in)'.")
        a = [str(exe), "run", url, "-o", out_dir, "--state", str(state), "--session", str(session),
             "--quality", qid]
        return Plan(a, str(state.parent), env)

    if e == "gytmdl":
        if not ff and not shutil.which("ffmpeg"):
            raise ToolError("gytmdl needs ffmpeg (Tools tab → ffmpeg → Install).")
        ffname = str(ff / ("ffmpeg.exe" if IS_WIN else "ffmpeg")) if ff else "ffmpeg"
        tmp = Path(tool["dir"]) / "temp"
        tmp.mkdir(parents=True, exist_ok=True)
        a = [str(exe), "-o", out_dir, "--temp-path", str(tmp), "--ffmpeg-path", ffname,
             "-i", qid, "--no-config-file"]
        cookies = Path(tool["dir"]) / "cookies.txt"
        if qid in ("141", "774") and not cookies.exists():
            raise ToolError("This quality needs YouTube Premium: export your cookies as a "
                            f"Netscape cookies.txt and save it as {cookies}")
        if qid in ("141", "774"):
            a += ["-c", str(cookies)]
        a.append(url)
        return Plan(a, out_dir, env)

    if e == "beatportdl":
        cfg = beatportdl_config(tool)
        if cfg is None or not beatportdl_logged_in(tool):
            raise ToolError("BeatportDL isn't set up yet: Tools tab → select BeatportDL → "
                            "'Open console (log in / set up)', answer its questions, then close the window.")
        beatportdl_apply_settings(cfg, out_dir, qid)
        if qid == "medium-hls" and not ff:
            raise ToolError("This quality needs ffmpeg (Tools tab → ffmpeg → Install).")
        return Plan([str(exe), url], str(exe.parent), env)

    if e == "recordpool-dl":
        prof = bpm_profile_dir(tool)
        if not prof.exists():
            raise ToolError("Not logged in to the record pool yet: Tools tab → select 'Record pool "
                            "downloader' → 'Open console (log in / set up)', log in, close the window.")
        pages = qid.split("-")[1] if qid.startswith("pages-") else "1"
        a = [str(exe), "download", url, "--out", out_dir, "--profile", str(prof), "--pages", pages]
        return Plan(a, out_dir, env)

    if e == "lucidadl":
        sub = lucida_kind(url)
        a = [str(exe), sub, url, "-s", "amazon", "-o", out_dir]
        if qid in ("flac", "wav", "opus"):
            a += ["--to", qid]
        elif qid.startswith("mp3-"):
            a += ["--to", "mp3", "--bitrate", qid.split("-")[1] + "k"]
        elif qid == "m4a":
            a += ["--to", "m4a", "--bitrate", "256k"]
        else:
            a += ["--keep-original"]
        env["LUCIDADL_HOME"] = str(lucida_home(tool))
        env["LUCIDADL_MUSIC"] = out_dir
        return Plan(a, out_dir, env)

    if e == "apple-music-downloader":
        _patch_amdl_config(Path(tool["dir"]), out_dir)
        a = [str(exe)]
        if qid.startswith("alac-"):
            rate = {"96": "96000", "48": "48000", "44": "44100"}[qid.split("-")[1]]
            a += ["--alac-max", rate]
        elif qid == "atmos":
            a += ["--atmos"]
        elif qid == "aac":
            a += ["--aac"]
        elif qid == "aac-lc":
            a += ["--aac", "--aac-type", "aac-lc"]
        a.append(url)
        return Plan(a, str(exe.parent), env)

    if e == "musicdl":
        client = tool.get("clients", {}).get(svc)
        if not client:
            raise ToolError(f"musicdl has no client configured for {SERVICES[svc].name} "
                            f"(edit tools/musicdl/tool.json).")
        a = [str(exe), "-p", url, "-m", client, "-i",
             json.dumps({client: {"work_dir": out_dir}})]
        return Plan(a, out_dir, env)

    if e in GUI_ENGINES:
        return Plan([str(exe)], str(exe.parent), env, gui=True)

    raise ToolError(f"Unknown engine {e}")


def _patch_amdl_config(tool_dir: Path, out_dir: str) -> None:
    """Point Apple Music Downloader's save folders at our output folder."""
    cfg = None
    for f in _walk_limited(tool_dir, 2):
        if f.name.lower() == "config.yaml":
            cfg = f
            break
    if cfg is None:
        return
    try:
        text = cfg.read_text(encoding="utf-8")
    except OSError:
        return
    val = '"' + out_dir.replace("\\", "/") + '"'
    new = re.sub(r"(?m)^(\s*)(alac-save-folder|atmos-save-folder|aac-save-folder)\s*:.*$",
                 lambda m: f"{m.group(1)}{m.group(2)}: {val}", text)
    if new == text and re.search(r"(?m)^paths\s*:", text):
        new = re.sub(r"(?m)^(\s+)(alac|atmos|aac)\s*:.*$",
                     lambda m: f"{m.group(1)}{m.group(2)}: {val}", text)
    if new != text:
        bak = cfg.with_suffix(".yaml.bak")
        if not bak.exists():
            shutil.copy2(cfg, bak)
        cfg.write_text(new, encoding="utf-8")


# --------------------------------------------------------------------------
# BeatportDL (Beatport / Beatsource)

def beatportdl_config(tool: dict) -> Optional[Path]:
    """beatportdl-config.yml, which BeatportDL writes next to itself on its first run."""
    exe = find_executable(tool)
    folders = [exe.parent] if exe else []
    folders.append(Path(tool["dir"]))
    for d in folders:
        f = d / "beatportdl-config.yml"
        if f.exists():
            return f
    return None


def beatportdl_logged_in(tool: dict) -> bool:
    """True once BeatportDL has a login token saved (it is created after a good login)."""
    cfg = beatportdl_config(tool)
    return bool(cfg and (cfg.parent / "beatportdl-credentials.json").exists())


def beatportdl_apply_settings(cfg: Path, out_dir: str, quality: str) -> None:
    """Change only 'downloads_directory' and 'quality' in BeatportDL's config.
    Every other line (including the login) is left exactly as it is."""
    text = cfg.read_text(encoding="utf-8")

    def setting(key: str, value: str, txt: str) -> str:
        line = f"{key}: '{value}'"                       # single quotes: no escaping of backslashes
        pat = re.compile(r"(?m)^" + re.escape(key) + r"\s*:.*$")
        if pat.search(txt):
            return pat.sub(lambda m: line, txt, count=1)
        return txt.rstrip("\n") + "\n" + line + "\n"

    new = setting("quality", quality, setting("downloads_directory", out_dir.replace("'", "''"), text))
    if new != text:
        cfg.write_text(new, encoding="utf-8")


# lucidadl (Amazon Music)
# --------------------------------------------------------------------------
def lucida_kind(url: str) -> str:
    """Which lucida sub-command fits an Amazon Music link: track, album or playlist."""
    u = urlparse(url)
    path = u.path.lower()
    if "playlist" in path:
        return "playlist"
    if "trackasin=" in u.query.lower() or "/tracks/" in path:
        return "track"
    return "album"


def bpm_profile_dir(tool: dict) -> Path:
    return Path(tool["dir"]) / "profile"


def console_cmdline(tool: dict) -> str | None:
    """Command line for tools whose 'Open console' runs the program with fixed arguments."""
    args = tool.get("console_args")
    exe = find_executable(tool)
    if not args or exe is None:
        return None
    prof = bpm_profile_dir(tool)
    parts = [a.replace("{profile}", str(prof)) for a in args]
    return " ".join(['"' + str(exe) + '"'] + ['"' + p + '"' if (" " in p or "\\" in p) else p for p in parts])


def lucida_home(tool: dict) -> Path:
    return Path(tool["dir"]) / "data"


def lucida_setup_done(tool: dict) -> bool:
    return (Path(tool["dir"]) / "setup_done.txt").exists()


def lucida_setup_cmdline(tool: dict) -> str:
    """Console command for the one-time 'lucida setup' (the marker file is written on success)."""
    exe = find_executable(tool)
    if exe is None:
        raise ToolError("lucidadl isn't installed yet (Tools tab → Install).")
    home = lucida_home(tool)
    home.mkdir(parents=True, exist_ok=True)
    marker = Path(tool["dir"]) / "setup_done.txt"
    if IS_WIN:
        return (f'set "LUCIDADL_HOME={home}" && "{exe}" setup && echo done> "{marker}"')
    return f'LUCIDADL_HOME="{home}" "{exe}" setup && echo done > "{marker}"'


# --------------------------------------------------------------------------
# Hiro sign-in
# --------------------------------------------------------------------------
def hiro_state_dir(tool: dict) -> Path:
    return Path(tool["dir"]) / "state"


def hiro_signed_in(tool: dict) -> bool:
    return (hiro_state_dir(tool) / "session.json").exists()


def hiro_login_cmdline(tool: dict, email: str) -> str:
    """Command line for a console window that signs in to Apple Music with Hiro.

    'device new' registers a device slot on the Apple account, so it only runs
    when this tool folder has no device identity yet.
    """
    exe = find_executable(tool)
    if exe is None:
        raise ToolError("Hiro isn't installed yet (Tools tab → Install).")
    state = hiro_state_dir(tool)
    state.mkdir(parents=True, exist_ok=True)
    has_identity = any(f.is_file() and f.name.lower() not in ("session.json", "store.json")
                       for f in state.rglob("*"))
    q = lambda x: '"' + str(x) + '"'
    steps = []
    if not has_identity:
        steps.append(f"{q(exe)} device new --username {q(email)} --state {q(state)}")
    steps.append(f"{q(exe)} login --email {q(email)} --state {q(state)}")
    return " && ".join(steps)


# --------------------------------------------------------------------------
# Running a plan
# --------------------------------------------------------------------------
PCT_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)\s*%")


class Runner:
    """Runs one subprocess at a time and can kill it (and its children)."""

    def __init__(self) -> None:
        self.proc: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self.stopped = False

    def run(self, plan: Plan, on_line: Callable[[str], None]) -> int:
        env = dict(os.environ)
        env.update(plan.env)
        flags = 0
        if IS_WIN:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with self._lock:
            if self.stopped:
                return -1
            self.proc = subprocess.Popen(
                plan.argv, cwd=plan.cwd, env=env, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                creationflags=flags, bufsize=0)
        buf = b""
        assert self.proc.stdout is not None
        while True:
            chunk = self.proc.stdout.read(1)
            if not chunk:
                break
            if chunk in (b"\n", b"\r"):
                if buf:
                    on_line(buf.decode("utf-8", errors="replace"))
                    buf = b""
            else:
                buf += chunk
        if buf:
            on_line(buf.decode("utf-8", errors="replace"))
        return self.proc.wait()

    def stop(self) -> None:
        with self._lock:
            self.stopped = True
            p = self.proc
        if p and p.poll() is None:
            try:
                if IS_WIN:
                    subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                                   capture_output=True,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                else:
                    p.terminate()
            except Exception:
                pass


def launch_gui(plan: Plan) -> None:
    flags = 0
    if IS_WIN:
        flags = getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen(plan.argv, cwd=plan.cwd, creationflags=flags, close_fds=True)


# --------------------------------------------------------------------------
# Updates & installs
# --------------------------------------------------------------------------
def http_json(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def latest_release(tool: dict) -> dict:
    return http_json(f"https://api.github.com/repos/{tool['repo']}/releases/latest")


def latest_version(tool: dict) -> str:
    """Return the newest available version string (raises on network errors)."""
    if tool["kind"] == "pip":
        if tool.get("track") == "commit":
            d = http_json(f"https://api.github.com/repos/{tool['repo']}/commits/"
                          f"{tool.get('branch', 'master')}")
            return d["sha"][:7]
        d = http_json(f"https://pypi.org/pypi/{tool['pip_name']}/json")
        return d["info"]["version"]
    d = latest_release(tool)
    if tool["kind"] == "ffmpeg":
        return (d.get("published_at") or d.get("tag_name") or "latest")[:10]
    return d.get("tag_name") or d.get("name") or "unknown"


def _norm(v: str) -> str:
    return v.strip().lstrip("vV").lower()


def update_state(tool: dict, installed: str, latest: str) -> str:
    if not installed:
        return "Not installed"
    if not latest:
        return "Installed"
    if installed.startswith("unknown"):
        return "Installed (version unknown)"
    if tool.get("track") == "commit":
        return "Up to date" if latest in installed else "Update available"
    return "Up to date" if _norm(installed).startswith(_norm(latest)) or _norm(latest) in _norm(installed) \
        else "Update available"


def system_python() -> list[str]:
    if not getattr(sys, "frozen", False):
        return [sys.executable]
    for cand in (["py", "-3"], ["python"], ["python3"]):
        if shutil.which(cand[0]):
            return cand
    raise ToolError("Python 3 was not found on this PC (needed to install this tool).",
                    "https://www.python.org/downloads/")


def download_file(url: str, dest: Path, progress: Callable[[int], None] | None = None) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=30) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(int(done * 100 / total))
    tmp.replace(dest)


def _run_quiet(argv: list[str], log: Callable[[str], None], cwd: str | None = None) -> int:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if IS_WIN else 0
    p = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=flags)
    assert p.stdout is not None
    for raw in iter(p.stdout.readline, b""):
        line = raw.decode("utf-8", errors="replace").rstrip()
        if line:
            log(line)
    return p.wait()


def _pick_asset(tool: dict, assets: list[dict]) -> Optional[dict]:
    rx = re.compile(tool["asset_regex"])
    hits = [a for a in assets if rx.search(a["name"])]
    avoid = tool.get("avoid_regex")
    if avoid and len(hits) > 1:
        nice = [a for a in hits if not re.search(avoid, a["name"])]
        hits = nice or hits
    return hits[0] if hits else None


def install_or_update(tool: dict, log: Callable[[str], None],
                      progress: Callable[[int], None] | None = None) -> str:
    """Install or update one tool. Returns the version string now installed."""
    folder = Path(tool["dir"])
    folder.mkdir(parents=True, exist_ok=True)
    kind = tool["kind"]
    log(f"== {tool['name']}: starting")

    if kind == "pip":
        py = system_python()
        vdir = _venv_dir(tool)
        if not (_venv_bin(tool) / ("python.exe" if IS_WIN else "python")).exists():
            log("Creating a private Python environment for this tool…")
            if _run_quiet(py + ["-m", "venv", str(vdir)], log) != 0:
                raise ToolError("Could not create the Python environment.")
        vpy = str(_venv_bin(tool) / ("python.exe" if IS_WIN else "python"))
        pip = [vpy, "-m", "pip", "--disable-pip-version-check"]

        def run_steps(steps: list) -> bool:
            return all(_run_quiet(pip + list(st), log) == 0 for st in steps)

        steps = tool.get("pip_steps") or [["install", "--upgrade", tool["pip_spec"]]]
        ok = run_steps(steps)
        if not ok and tool.get("pip_fallback_steps"):
            if shutil.which("git"):
                log("First method failed; trying again through git…")
                ok = run_steps(tool["pip_fallback_steps"])
            else:
                raise ToolError("pip could not download this tool (see the log). If your network "
                                "blocks GitHub downloads, install Git for Windows and try again.",
                                "https://git-scm.com/download/win")
        if not ok:
            raise ToolError("pip could not install this tool (see the log).")
        want = tool.get("expect_origin")
        if want:
            origin = installed_origin(tool)
            if want.lower() not in origin.lower():
                raise ToolError(f"{tool['name']} was installed from '{origin or 'unknown'}', not from "
                                f"{want}. Nothing was changed on your fork; try Install again.")
            log(f"Verified: installed from github.com/{want}")
        if tool.get("track") == "commit":
            version = latest_version(tool)
        else:
            out: list[str] = []
            _run_quiet([vpy, "-m", "pip", "show", tool["pip_name"]], out.append)
            version = next((l.split(":", 1)[1].strip() for l in out if l.lower().startswith("version:")),
                           "unknown")
        (folder / "version.txt").write_text(version, encoding="utf-8")
        log(f"== {tool['name']}: installed {version}")
        return version

    rel = latest_release(tool)
    asset = _pick_asset(tool, rel.get("assets", []))
    if asset is None:
        raise ToolError(
            f"Couldn't find a matching download in {tool['repo']}'s latest release. "
            f"Download it by hand into {folder} (the app will find it), or adjust "
            f"asset_regex in tools/{tool['id']}/tool.json.",
            f"https://github.com/{tool['repo']}/releases/latest")
    name = asset["name"]
    log(f"Downloading {name}…")
    dest = folder / (name + ".dl")
    download_file(asset["browser_download_url"], dest, progress)

    if kind == "ffmpeg":
        bindir = folder / "bin"
        bindir.mkdir(exist_ok=True)
        with zipfile.ZipFile(dest) as z:
            for m in z.namelist():
                base = os.path.basename(m).lower()
                if base in ("ffmpeg.exe", "ffprobe.exe"):
                    with z.open(m) as src, open(bindir / base, "wb") as out_f:
                        shutil.copyfileobj(src, out_f)
        dest.unlink(missing_ok=True)
        version = (rel.get("published_at") or "latest")[:10]
    else:
        # Keep the old copy so the user can roll back (tools/<id>/previous).
        old = find_executable(tool)
        if old and old.parent == folder:
            prev = folder / "previous"
            prev.mkdir(exist_ok=True)
            shutil.copy2(old, prev / f"{time.strftime('%Y%m%d-%H%M%S')}-{old.name}")
            if old.name != name:
                old.unlink(missing_ok=True)
        if name.lower().endswith(".zip"):
            with zipfile.ZipFile(dest) as z:
                z.extractall(folder)
            dest.unlink(missing_ok=True)
        else:
            dest.replace(folder / name)
        version = rel.get("tag_name") or "unknown"
    (folder / "version.txt").write_text(version, encoding="utf-8")
    log(f"== {tool['name']}: installed {version}")
    return version
