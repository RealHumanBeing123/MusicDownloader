TUNEHARBOR
==========
One window for your music downloaders. Paste links, put them in a queue, pick
a quality, press "Download all".

HOW TO START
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

WHICH DOWNLOADER HANDLES WHAT
  YouTube      yt-dlp
  SoundCloud   scdl  (or yt-dlp / musicdl - choose in the Downloader box)
  Spotify      spotDL  (audio is matched from YouTube Music)
  Tidal        tidal-dl  (first use: Tools tab > select it > "Open console (log in / set up)")
  Bandcamp     yt-dlp  (or BandcampDownloader, which opens its own window)
  Deezer       Deemix Remastered - opens its window (no command line exists)
  Qobuz        QobuzDownloaderX - opens its window (no command line exists)
  Apple Music  Hiro (standalone; needs an Apple Music subscription and a one-time sign-in)
               or Apple Music Downloader (needs its own separate "wrapper" running)
  Audius       musicdl - always YOUR fork (RealHumanBeing123/musicDLfork), see below
  BPM Supreme, DJCity, Beatjunkies
               Record pool downloader (your RecordPoolDLfork; uses Microsoft Edge)
  Amazon Music lucidadl (automatic; no Amazon login, but a one-time "set up" step)
  Mixcloud, Audiomack, JioSaavn, Jamendo, Bilibili, HearThis.at, BandLab, ReverbNation,
  Zing MP3, Ximalaya
               yt-dlp (automatic; free content only, quality is what the site serves)
  YouTube Music
               gytmdl (tags, covers, lyrics; or plain yt-dlp)
  NetEase, QQ Music, Kugou, Kuwo, JOOX, ccMixter
               musicdl (playlist links only; free content only, no VIP accounts)
  Beatport, Beatsource
               BeatportDL (needs a Beatport/Beatsource streaming plan; one-time log in)
For the three "opens app" tools TuneHarbor copies your queued links to the
clipboard and starts the app; paste them there and choose quality/folder in it.

QUALITY
The Quality box only lists what the chosen downloader really supports:
  scdl      whatever SoundCloud serves (about 128 kbps; 256 kbps AAC with Go+;
            or the uploader's original file), plus Opus / MP3-only / FLAC-of-original
  yt-dlp    best original, MP3 320/256/192/128, M4A, Opus, FLAC, WAV, and video
  spotDL    MP3 (auto/320/256/192/128), M4A, Opus, FLAC, WAV - but the source is
            about 128 kbps, so higher settings only re-encode
  tidal-dl  Normal / High / HiFi / Master
  lucidadl  best original (usually FLAC), FLAC, MP3 320/256/192, M4A 256, Opus, WAV
            (what you actually get depends on what the service offers through lucida.to)
  BeatportDL FLAC 44.1 kHz, AAC 256, AAC 128 (and AAC 128 HLS); what works depends on your plan
  Hiro      ALAC lossless, Hi-Res lossless, Dolby Atmos, AC-3, AAC, Automatic
  Apple Music Downloader   ALAC (192/96/48/44.1 kHz), Atmos, AAC, AAC-LC
"FLAC"/"WAV" from a lossy source is just a bigger file, not better sound.

UPDATING OR SWAPPING A DOWNLOADER
 - Tools & updates > "Check for updates" compares each tool with its newest
   release. "Install / update" downloads it into its folder. The old copy goes
   to tools\<name>\previous so you can roll back.
 - To swap by hand: delete/replace the files in tools\<name>\ (for example drop a
   new yt-dlp.exe in tools\yt-dlp\). TuneHarbor finds the program by file name.
   Tools installed with pip (scdl, spotDL, tidal-dl, musicdl, Hiro, lucidadl) live in a "venv"
   sub-folder; to swap one, delete that venv folder and press Install.
 - Each folder has a tool.json. If a project renames its release files, edit
   "asset_regex" there. For musicdl, "clients" maps each service to its client name.

APPLE MUSIC WITH HIRO (one-time sign-in)
 Hiro is a separate, self-contained Python tool (github.com/SyngUp/Hiro) - it is not
 a "wrapper" for Apple Music Downloader, it replaces the need for one.
 1. Tools & updates > select Hiro > "Install / update selected".
 2. With Hiro still selected press "Open console (log in / set up)", type your Apple ID email,
    then enter your password (and the 6-digit code Apple sends) in the console window.
 3. Paste an Apple Music link and press Download all.
 The first sign-in registers this PC as a device on your Apple account, and accounts
 have a limited number of device slots, so only do it once. Your sign-in lives in
 tools\hiro\state (TuneHarbor never stores your password). If the session expires,
 just press "Open console (log in / set up)" again.
 If installing Hiro fails because your network blocks GitHub downloads, install Git for
 Windows (git-scm.com) and press Install again.

AMAZON MUSIC WITH LUCIDADL
 lucidadl (github.com/Jude-A/lucidadl) fetches through the lucida.to website, so it
 does NOT need your Amazon login. It does need a one-time setup:
 1. Tools & updates > select lucidadl > "Install / update selected".
 2. With lucidadl selected press "Open console (log in / set up)" and let it finish.
    (If you skip this, TuneHarbor offers to do it the first time you queue an Amazon link.)
 3. Paste a music.amazon.* link (track, album or playlist) and press Download all.
 Its settings are kept inside tools\lucidadl\data. Because it depends on a third-party
 site, it can stop working when that site changes; "Check for updates" and Install again
 usually fixes it. A browser window may briefly open if the site asks for a check.

YOUTUBE MUSIC WITH GYTMDL
 gytmdl (github.com/glomatico/gytmdl) downloads YouTube Music songs, albums and playlists
 and tags them with the proper track numbers, square covers and lyrics. Install it in
 Tools & updates (it also needs ffmpeg). 128 kbps (Opus or AAC) needs no account. For 256
 kbps you need YouTube Premium: export your browser cookies in Netscape format as
 cookies.txt and save it in tools\gytmdl. The file only stays on your PC. YouTube cookies
 expire quickly, so export a fresh one when it stops working. Links from
 music.youtube.com use gytmdl by default; you can switch the engine to yt-dlp.

NETEASE, QQ, KUGOU, KUWO, JOOX, CCMIXTER WITH MUSICDL
 These use your musicdl fork. Paste PLAYLIST links (Kugou links look like
 .../special/single/NUMBER.html). Only what each site gives away for free is downloaded;
 VIP-only songs fail. The services are Chinese-language and their web interfaces change
 often, so expect breakage from time to time (Install again to update).

BEATPORT AND BEATSOURCE WITH BEATPORTDL
 BeatportDL (github.com/unspok3n/beatportdl) downloads from your own Beatport or
 Beatsource streaming plan. FLAC and AAC 256 need the Professional plan, AAC 128 needs
 Advanced, and the "HLS" option works with Essential and needs ffmpeg.
 1. Tools & updates > select BeatportDL > "Install / update selected".
 2. Press "Open console (log in / set up)". It asks for your username, password,
    a download folder and a quality. Answer, then close the window. TuneHarbor never
    sees your password: you type it into BeatportDL, which keeps it in
    tools\beatportdl\beatportdl-config.yml (readable text, so don't share that folder).
 3. Paste Beatport/Beatsource links (track, release, playlist, chart, label, artist)
    and press Download all. Before each download TuneHarbor sets only the folder and
    quality lines in that config file to what you picked in TuneHarbor.
 Note: this was written from the project's documentation and could not be tried with a
 real subscription. If it fails, the console shows the reason.

RECORD POOLS: BPM SUPREME, DJCITY, BEATJUNKIES (need your own subscriptions)
 Installed from your fork github.com/RealHumanBeing123/RecordPoolDLfork, which adds a
 prompt-free command, "bpmsupreme-dl". It drives Microsoft Edge (already on Windows)
 with its own profile in tools\recordpool-dl\profile, so your normal Edge is untouched.
 1. Tools & updates > select "Record pool downloader" > Install / update selected.
 2. Press "Open console (log in / set up)": Edge opens one tab per pool. Log in to the
    pools you use, then close that window. (The first run also downloads Edge's driver.)
 3. On the pool's website filter the list how you like (genre, new releases, a crate...),
    paste that page's link, choose how many pages (Quality box), Download all.
 Files go to TuneHarbor's output folder; the pool chooses the file format.
 DJCity: paste a single record page (www.djcity.com/records/...) or a list of records.
 DJCity requires a rating before it lets you download, so each track gets 4 stars.
 If Edge says it "failed to start / crashed": close every Edge window this tool opened
 (including the login window) and try again; the tool also closes its own leftovers and
 retries once. After an update to the fork, press "Install / update selected" again.
 If nothing is found it saves the page it saw as _<pool>_debug_page.html in the output
 folder, which is what's needed to fix the selectors.
 These sites' page layouts may have changed since the original author wrote the code
 (untested against the live sites); if it finds no tracks, the selectors in the fork
 (bpmdl/pools.py) need updating.

YOUR AUDIUS FORK
 musicdl (used for Audius) is installed only from your fork,
 github.com/RealHumanBeing123/musicDLfork (main branch). Install first removes any
 musicdl already in the tool's private environment, installs the fork's zip, then
 checks pip's record of where it came from and refuses if it is not your fork.
 Update checks also look at your fork's latest commit. If an older tool.json still points
 at the original project, TuneHarbor rewrites it to your fork when it starts; press
 Install once to replace the old copy.

GOOD TO KNOW
 - musicdl is marked experimental because link support varies by source.
 - The tidal-dl project's own page now points Windows users elsewhere; if it stops
   working with Tidal, swap it for a newer tool the same way.
 - Cookies / tokens (Settings tab) are optional: browser cookies for yt-dlp,
   a SoundCloud auth token for scdl.
 - TuneHarbor only launches the downloaders; use them for content you have the
   right to download, with your own accounts, and follow each service's terms.
