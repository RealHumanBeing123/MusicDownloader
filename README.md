# 🎵 TuneHarbor

**One window for your music downloaders.**

Paste links, add them to a queue, choose a quality, and click **Download all**. 

This project also required fixing some of the existing downloaders, but not all are seamlessly integrated into the UI due to certain limitations. However, there's no need for a CLI with any of these so only what's contained within the UI is what you need (sometimes a login like for deezer). Some of the integrated downloaders allow for downloading things outside of what I've listed, so the actual supported website list is longer than you'd think.

## 🚀 Getting started

1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/). Check **Add python.exe to PATH** during installation.
2. Double-click `Start TuneHarbor.bat`. On first launch, it creates a private `runtime` folder. Later starts are faster.
3. In **Tools & updates**, click **Install / update everything**. Alternatively, TuneHarbor will offer to install a required tool when you queue a link.
4. In **Download**, paste a link and press **Enter**. Add more links, choose a downloader and quality, then click **Download all**.

## 🖥️📸 Screenshots

<img width="777" height="577" alt="TH1" src="https://github.com/user-attachments/assets/600c2e22-319e-4c09-a86c-6a9d4f49e946" />

<img width="867" height="851" alt="TH2" src="https://github.com/user-attachments/assets/3219c1eb-a3d6-4d7c-95da-70c4bd11fed7" />

<img width="875" height="684" alt="TH3" src="https://github.com/user-attachments/assets/372a43cf-278f-486c-9f12-be298d2cfe47" />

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
| YouTube | [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Audio and video |
| YouTube Music | [gytmdl](https://github.com/glomatico/gytmdl) | Tags, square covers and lyrics; 128 kbps free, 256 kbps needs Premium plus a `cookies.txt` in `tools/gytmdl` (or use yt-dlp) |
| Mixcloud, Audiomack, JioSaavn, Jamendo, Bilibili, HearThis.at, BandLab, ReverbNation, Zing MP3, Ximalaya | [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Free content only |
| NetEase, QQ Music, Kugou, Kuwo, JOOX, ccMixter | [musicdl (my fork)](https://github.com/RealHumanBeing123/musicDLfork) | Playlist links only; free content only, no VIP accounts |
| SoundCloud | [scdl](https://github.com/imthaghost/scdl) | Or use yt-dlp / musicdl via the Downloader box |
| Spotify | [spotDL](https://github.com/spotdl/spotify-downloader) | Matches audio from YouTube Music |
| Tidal | [tidal-dl](https://github.com/yaronzz/tidal-media-downloader) | First use: **Tools & updates → tidal-dl → Open console (log in)** |
| Bandcamp | [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Or BandcampDownloader, which opens its own window |
| Deezer | [Deemix Remastered](https://github.com/DRAZY/deemix-remastered) | Opens its own window, login required |
| Qobuz | [QobuzDownloaderX](https://github.com/ImAiiR/QobuzDownloaderX) | Opens its own window, login required |
| Apple Music | [Hiro](https://github.com/SyngUp/Hiro) | Standalone, no wrapper needed; one-time sign-in via **Open console (log in / set up)**. [Apple Music Downloader](https://github.com/zhaarey/apple-music-downloader) is still available (needs its own wrapper) |
| Amazon Music | [lucidadl](https://github.com/Jude-A/lucidadl) | No Amazon login (works through lucida.to); one-time setup via **Open console (log in / set up)** |
| Beatport, Beatsource | [BeatportDL](https://github.com/unspok3n/beatportdl) | Needs a Beatport/Beatsource streaming plan; log in once via **Open console (log in / set up)** (FLAC needs Professional) |
| BPM Supreme, DJCity, Beatjunkies | [RecordPoolDLfork](https://github.com/RealHumanBeing123/RecordPoolDLfork) | My fork of recordpool-dl; uses Microsoft Edge with its own profile; needs your own subscriptions and a one-time login (**Open console (log in / set up)**) |
| Audius | [musicdl](https://github.com/RealHumanBeing123/musicDLfork) | Experimental; always installed from my own fork (checked after install) |

For **Deemix Remastered**, **QobuzDownloaderX**, and **BandcampDownloader**, TuneHarbor copies queued links to your clipboard and launches the application. Paste the links there and select quality and save folder in that application.

## 🎚️ Quality options

The **Quality** box lists only settings supported by the selected downloader.

| Downloader | Options |
|---|---|
| scdl | SoundCloud source quality (often about 128 kbps; 256 kbps AAC with Go+; or uploader's original file), plus Opus, MP3-only, or FLAC of original |
| yt-dlp | Best original, MP3 320/256/192/128, M4A, Opus, FLAC, WAV, video |
| spotDL | MP3 auto/320/256/192/128, M4A, Opus, FLAC, WAV |
| tidal-dl | Normal, High, HiFi, Master |
| Apple Music (Hiro) | ALAC, Hi-Res, Atmos, AC-3, AAC, Automatic |
| Apple Music Downloader | ALAC 192/96/48/44.1 kHz, Atmos, AAC, AAC-LC |
| lucidadl (Amazon) | Original (usually FLAC), FLAC, MP3 320/256/192, M4A, Opus, WAV |
| BeatportDL | FLAC 44.1 kHz, AAC 256, AAC 128, AAC 128 HLS (depends on your plan) |
| gytmdl | Opus 128, AAC 128, Opus 256 and AAC 256 (the 256 kbps ones need Premium and cookies) |
| Record pools | Number of pages to download; the pool chooses the file format |

> [!IMPORTANT]
> Converting lossy audio to FLAC or WAV does **not** restore lost quality. It usually only produces a larger file. spotDL matches audio from YouTube Music; selecting a higher bitrate may simply re-encode the source.

## 🔧 Updates and manual replacements

### Check for updates

1. Open **Tools & updates** and click **Check for updates**.
2. Click **Install / update** for a downloader to fetch its latest available release.
3. The old version is stored in `tools/<name>/previous/` for rollback.

### Replace a downloader manually

- Replace files in `tools/<name>/`. For example, place a new `yt-dlp.exe` in `tools/yt-dlp/`. TuneHarbor recognizes the executable filename.
- The pip-installed tools (**scdl**, **spotDL**, **tidal-dl**, **musicdl**, **Hiro**, **lucidadl**, **Record pool downloader**) use a `venv` subfolder. Delete that folder and click **Install** to recreate it.
- Each tool directory contains `tool.json`. If release filenames change, adjust `asset_regex`. For musicdl, the `clients` mapping assigns services to client names.

## 🧪 Notes and limitations

- **musicdl** installs from my fork's `main` branch rather than PyPI (the install is verified to come from the fork). Its source support varies, so it is considered experimental.
- **BPM Supreme, DJCity and Beatjunkies** depend on each website's page layout and are untested against the live sites; if one reports no tracks, the selectors in the fork's `bpmdl/pools.py` may need updating. DJCity requires a rating before download, so tracks are rated 4 stars.
- **lucidadl** relies on a third-party website (lucida.to) and can break when it changes.
- The **tidal-dl** project directs Windows users elsewhere. If it stops working with Tidal, it can be replaced like other downloaders.
- In **Settings**, optional authentication includes browser cookies for **yt-dlp** and a SoundCloud token for **scdl**.
- Some downloaders launch their own application, rather than working directly within TuneHarbor.

## ⚠️ Responsible use

TuneHarbor launches third-party downloaders. Use them only for content you have the right to download, with your own accounts, and comply with each service's terms and applicable laws.
