## TUNEHARBOR
==========
One window for your music downloaders. Paste links, put them in a queue, pick
a quality, press "Download all".

$$ HOW TO START
1. Install Python 3.10+ from python.org if you don't have it
   (tick "Add python.exe to PATH" in the installer).
2. Double-click "Start TuneHarbor.bat". The first start takes about a minute
   (it sets up a private "runtime" folder). After that it opens straight away.
3. Open the "Tools & updates" tab and press "Install / update everything".
   (If you skip this, TuneHarbor offers to install whatever a queued link needs.)
4. Download tab: paste a link, press Enter, repeat. "Download all" runs the queue.

You can move the whole folder anywhere; everything stays inside it:

  TuneHarbor\
    Start TuneHarbor.bat
    downloads\            default save folder (change it in the app)
    tools\                one sub-folder per downloader (see below)
    runtime\              TuneHarbor's own Python (created on first start)
    settings.json         theme, save folder, options

## WHICH DOWNLOADER HANDLES WHAT
  YouTube      yt-dlp
  SoundCloud   scdl  (or yt-dlp / musicdl - choose in the Downloader box)
  Spotify      spotDL  (audio is matched from YouTube Music)
  Tidal        tidal-dl  (first use: Tools tab > select it > "Open console (log in)")
  Bandcamp     yt-dlp  (or BandcampDownloader, which opens its own window)
  Deezer       Deemix Remastered - opens its window (no command line exists)
  Qobuz        QobuzDownloaderX - opens its window (no command line exists)
  Apple Music  Apple Music Downloader (needs its "wrapper" running; see its README)
  Audius       musicdl (experimental)
For the three "opens app" tools TuneHarbor copies your queued links to the
clipboard and starts the app; paste them there and choose quality/folder in it.

## QUALITY
The Quality box only lists what the chosen downloader really supports:
  scdl      whatever SoundCloud serves (about 128 kbps; 256 kbps AAC with Go+;
            or the uploader's original file), plus Opus / MP3-only / FLAC-of-original
  yt-dlp    best original, MP3 320/256/192/128, M4A, Opus, FLAC, WAV, and video
  spotDL    MP3 (auto/320/256/192/128), M4A, Opus, FLAC, WAV - but the source is
            about 128 kbps, so higher settings only re-encode
  tidal-dl  Normal / High / HiFi / Master
  Apple     ALAC (192/96/48/44.1 kHz), Atmos, AAC, AAC-LC
"FLAC"/"WAV" from a lossy source is just a bigger file, not better sound.

## UPDATING OR SWAPPING A DOWNLOADER
 - Tools & updates > "Check for updates" compares each tool with its newest
   release. "Install / update" downloads it into its folder. The old copy goes
   to tools\<name>\previous so you can roll back.
 - To swap by hand: delete/replace the files in tools\<name>\ (for example drop a
   new yt-dlp.exe in tools\yt-dlp\). TuneHarbor finds the program by file name.
   Tools installed with pip (scdl, spotDL, tidal-dl, musicdl) live in a "venv"
   sub-folder; to swap one, delete that venv folder and press Install.
 - Each folder has a tool.json. If a project renames its release files, edit
   "asset_regex" there. For musicdl, "clients" maps each service to its client name.

## GOOD TO KNOW
 - musicdl is installed from its GitHub master branch (newer than PyPI); it is
   marked experimental because its link support varies by source.
 - The tidal-dl project's own page now points Windows users elsewhere; if it stops
   working with Tidal, swap it for a newer tool the same way.
 - Cookies / tokens (Settings tab) are optional: browser cookies for yt-dlp,
   a SoundCloud auth token for scdl.
 - TuneHarbor only launches the downloaders; use them for content you have the
   right to download, with your own accounts, and follow each service's terms.
