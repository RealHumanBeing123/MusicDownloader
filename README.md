# 🎵 TuneHarbor

**One window for your music downloaders.**

Paste links, add them to a queue, choose a quality, and click **Download all**.

## 🚀 Getting started

1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/). Check **Add python.exe to PATH** during installation.
2. Double-click `Start TuneHarbor.bat`. On first launch, it creates a private `runtime` folder. Later starts are faster.
3. In **Tools & updates**, click **Install / update everything**. Alternatively, TuneHarbor will offer to install a required tool when you queue a link.
4. In **Download**, paste a link and press **Enter**. Add more links, choose a downloader and quality, then click **Download all**.

## 📁 Folder layout

The whole folder can be moved. TuneHarbor keeps its files together:

```text
TuneHarbor/
├── Start TuneHarbor.bat
├── downloads/       Default save folder (changeable in app)
├── tools/           A subfolder for each downloader
├── runtime/         Private Python environment (created on first run)
└── settings.json    Theme, saving location, and options
```

## 🎧 Supported services and downloaders

| Service | Downloader | Notes |
|---|---|---|
| YouTube | yt-dlp | Audio and video |
| SoundCloud | scdl | Or use yt-dlp / musicdl via the Downloader box |
| Spotify | spotDL | Matches audio from YouTube Music |
| Tidal | tidal-dl | First use: **Tools & updates → tidal-dl → Open console (log in)** |
| Bandcamp | yt-dlp | Or BandcampDownloader, which opens its own window |
| Deezer | Deemix Remastered | Opens its own window; no command-line interface |
| Qobuz | QobuzDownloaderX | Opens its own window; no command-line interface |
| Apple Music | Apple Music Downloader | Requires its wrapper to be running; see its README |
| Audius | musicdl | Experimental |

For **Deemix Remastered**, **QobuzDownloaderX**, and **BandcampDownloader**, TuneHarbor copies queued links to your clipboard and launches the application. Paste the links there and select quality and save folder in that application.

## 🎚️ Quality options

The **Quality** box lists only settings supported by the selected downloader.

| Downloader | Options |
|---|---|
| scdl | SoundCloud source quality (often about 128 kbps; 256 kbps AAC with Go+; or uploader's original file), plus Opus, MP3-only, or FLAC of original |
| yt-dlp | Best original, MP3 320/256/192/128, M4A, Opus, FLAC, WAV, video |
| spotDL | MP3 auto/320/256/192/128, M4A, Opus, FLAC, WAV |
| tidal-dl | Normal, High, HiFi, Master |
| Apple Music | ALAC 192/96/48/44.1 kHz, Atmos, AAC, AAC-LC |

> [!IMPORTANT]
> Converting lossy audio to FLAC or WAV does **not** restore lost quality. It usually only produces a larger file. spotDL matches audio from YouTube Music; selecting a higher bitrate may simply re-encode the source.

## 🔧 Updates and manual replacements

### Check for updates

1. Open **Tools & updates** and click **Check for updates**.
2. Click **Install / update** for a downloader to fetch its latest available release.
3. The old version is stored in `tools/<name>/previous/` for rollback.

### Replace a downloader manually

- Replace files in `tools/<name>/`. For example, place a new `yt-dlp.exe` in `tools/yt-dlp/`. TuneHarbor recognizes the executable filename.
- The pip-installed tools (**scdl**, **spotDL**, **tidal-dl**, **musicdl**) use a `venv` subfolder. Delete that folder and click **Install** to recreate it.
- Each tool directory contains `tool.json`. If release filenames change, adjust `asset_regex`. For musicdl, the `clients` mapping assigns services to client names.

## 🧪 Notes and limitations

- **musicdl** installs from its GitHub `master` branch rather than PyPI. Its source support varies, so it is considered experimental.
- The **tidal-dl** project directs Windows users elsewhere. If it stops working with Tidal, it can be replaced like other downloaders.
- In **Settings**, optional authentication includes browser cookies for **yt-dlp** and a SoundCloud token for **scdl**.
- Some downloaders launch their own application, rather than working directly within TuneHarbor.

## ⚠️ Responsible use

TuneHarbor launches third-party downloaders. Use them only for content you have the right to download, with your own accounts, and comply with each service's terms and applicable laws.
