# 🎵 TuneHarbor

**One window for all your music downloaders.**

TuneHarbor is a Windows desktop application that brings multiple music downloaders together in one convenient interface.

Paste links, add them to a queue, choose your preferred audio quality, and click **Download all**.

No need to manage multiple command-line tools or switch between different applications.

---

## 🚀 Getting Started

### 1. Install Python

Install **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/).

> [!IMPORTANT]
> During installation, make sure to check **"Add python.exe to PATH"**.

### 2. Launch TuneHarbor

Double-click:

`Start TuneHarbor.bat`

On the first launch, TuneHarbor automatically creates a private Python environment inside its `runtime` folder.

The initial setup takes approximately one minute. Subsequent launches are much faster.

### 3. Install the Downloaders

1. Open the **Tools & updates** tab.
2. Click **Install / update everything**.
3. TuneHarbor will download and configure the supported downloader tools.

> [!TIP]
> You can skip this step if you prefer. TuneHarbor will offer to install the required downloader when you add a link that needs it.

### 4. Download Music

1. Open the **Download** tab.
2. Paste a music link.
3. Press **Enter** to add it to the queue.
4. Repeat for additional links.
5. Select your preferred downloader and audio quality.
6. Click **Download all**.

TuneHarbor will process the queued downloads.

---

## 📁 Portable Installation

TuneHarbor keeps its runtime, settings, downloaded tools, and music files within its own directory.

You can move the entire folder to another location without reinstalling everything.

### Folder Structure

```text
TuneHarbor/
│
├── Start TuneHarbor.bat
│
├── downloads/
│   └── Default music download location
│
├── tools/
│   └── Individual downloader installations
│
├── runtime/
│   └── Private Python environment
│
└── settings.
