<img src="https://raw.githubusercontent.com/MatteoGuadrini/mkpl/main/img/mkpl_logo.svg" alt="mkpl" title="mkpl" align="right" width="150"/> **make_playlist**: Playlist maker
======

# mkpl

**A command-line tool to create M3U playlist files automatically from your local audio and video collection.**

`mkpl` scans directories, filters media files by format, name pattern, size, BPM, duration and metadata tags, then writes a standards-compliant M3U playlist with optional `EXTINF` metadata, cover image references, remote links and merged playlists.

---

## Table of Contents

1. [Features](#features)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [Command Arguments](#command-arguments)
5. [Examples](#examples)
6. [Python Module Usage](#python-module-usage)
7. [Supported Formats](#supported-formats)
8. [Tag Filtering](#tag-filtering)
9. [How It Works](#how-it-works)
10. [Contributing](#contributing)
11. [License & Acknowledgments](#license--acknowledgments)

---

## Features

- Recursively scans one or more directories for multimedia files.
- Detects audio and video files from a broad built-in extension list, with the ability to add custom formats.
- Filters by include/exclude regular expressions, file format, file size, BPM, track length and maximum track count.
- Reads metadata tags (artist, title, album, genre, bpm, etc.) from MP3, MP4/M4A, FLAC and WMA files using **mutagen**.
- Writes M3U playlists with optional `#EXTINF` duration/artist/title lines and a playlist image.
- Supports remote HTTP links inside the playlist and merging of existing playlists.
- Sorts by name, date, track, year, size, length, BPM or publisher, with optional shuffle and descending order.
- Optional interactive confirmation, file counting, splitting by directory and caching.
- Configurable text encoding (UTF-8, ASCII, UNICODE).
- Can be used as a CLI tool or imported as a Python library.

---

## Installation

To install `mkpl`, choose one of the following methods.

### Option 1: PyPI Installation (Recommended)

To install with `pip`:

```console
# Install make_playlist package (deprecated)
pip install make_playlist
# Use user-space
pip install --user make_playlist
```

Use external tools like [`pipx`](https://pipx.pypa.io/stable/) and/or [`uv`](https://docs.astral.sh/uv/) (they create virtual environments for you); upgrading is done via a specific subcommand:

```console
pipx install make_playlist && pipx upgrade-all || uv pip install make_playlist --upgrade
```

Deactivate the externally managed file, temporarily or permanently:

```console
pip install make_playlist --break-system-packages || python3 -m pip config set global.break-system-packages true
```

### Option 2: From Source

```console
$ git clone https://github.com/MatteoGuadrini/mkpl.git
$ cd mkpl
$ pip install .
```

Or run the script directly:

```bash
python mkpl.py --help
```

---

## Command Arguments

`mkpl` supports numerous command-line arguments for flexible playlist creation. The positional `playlist` argument is the output playlist file name; if omitted, it defaults to the current directory name.

### Basic Options

| Short | Long | Description | Arguments |
|-------|------|-------------|-----------|
| -d | --directories | Directories containing multimedia files | Path of directories |
| -e | --exclude-dirs | Exclude specific directory paths | Path of directories |
| -r | --recursive | Recursively search directories | - |

### File Format Options

| Short | Long | Description | Arguments |
|-------|------|-------------|-----------|
| -f | --format | Select only a specific file format | Format (e.g., mp3, mkv) |
| -i | --include | Include additional file formats | Format list (e.g., mp3 mp4) |
| -p | --pattern | Include files matching regex pattern | Regular expression list |
| -P | --exclude-pattern | Exclude files matching regex pattern | Regular expression list |

### File Size, BPM & Duration Filters

| Short | Long | Description | Arguments |
|-------|------|-------------|-----------|
| -z | --size | Minimum file size | Bytes, kb, mb, gb (e.g., 2mb) |
| -A | --max-size | Maximum file size | Bytes, kb, mb, gb (e.g., 4mb) |
| -M | --length | Minimum track length | Seconds |
| -X | --max-length | Maximum track length | Seconds |
| -b | --bpm | Minimum beats per minute | BPM |
| -B | --max-bpm | Maximum beats per minute | BPM |

### Playlist Configuration

| Short | Long | Description | Arguments |
|-------|------|-------------|-----------|
| -t | --title | Set playlist title | Title string |
| -g | --encoding | Set text encoding | UTF-8, ASCII, UNICODE |
| -I | --image | Set playlist cover image | Image file path |
| -m | --max-tracks | Limit number of tracks | Number |

### File Management

| Short | Long | Description | Arguments |
|-------|------|-------------|-----------|
| -F | --file | Add additional files | File paths |
| -Q | --audio | Include only audio files | - |
| -W | --video | Include only video files | - |
| -l | --link | Add remote file links | HTTP/HTTPS URLs |
| -j | --join | Join other playlist files | Playlist file paths |
| -k | --other-playlists | Include other playlists | Playlist file paths |

### Sorting & Ordering

| Short | Long | Description |
|-------|------|-------------|
| -o | --orderby-name | Sort by filename |
| -O | --orderby-date | Sort by creation date |
| -T | --orderby-track | Sort by track number |
| -y | --orderby-year | Sort by year metadata |
| -Z | --orderby-size | Sort by file size |
| -L | --orderby-length | Sort by track duration |
| -G | --orderby-bpm | Sort by BPM (beat per minute) |
| -H | --orderby-publisher | Sort by publisher |
| -s | --shuffle | Randomize track order |
| -D | --descending | Reverse sort order |

### Output & Processing

| Short | Long | Description |
|-------|------|-------------|
| -a | --absolute | Use absolute file paths |
| -u | --unique | Remove duplicate files |
| -c | --append | Append to existing playlist |
| -w | --windows | Use Windows path separators |
| -x | --unix | Use Unix path separators |
| -U | --url-chars | Apply URL encoding to paths |
| -N | --add-info | Include file metadata (#EXTINF) |
| -K | --add-info-interactive | Include file metadata (#EXTINF), interactive |

### Interactive & Utility Options

| Short | Long | Description |
|-------|------|-------------|
| -R | --interactive | Confirm each file before adding |
| -C | --count | Count files when creating playlist |
| -S | --split | Split into separate playlists by directory |
| -Y | --filter | Filter by metadata (artist, album, etc.) |
| -n | --cache | Cache results (seconds) |
| -v | --verbose | Enable debug output |
| -E | --explain-error | Show detailed error traceback |
| -V | --version | Display version information |
| -h | --help | Show help message |

**Mutually exclusive groups:**

- `--audio` and `--video` cannot be used together.
- Path separator options (`--windows`, `--unix`) are grouped separately.

---

## Examples

### Basic Usage

1. **Create a playlist for one music album:**

    ```bash
    cd myalbum
    mkpl myalbum.m3u
    # or use default naming
    mkpl
    ```

### Directory & Format Filtering

2. **Create playlist from specific format:**

    ```bash
    mkpl -d HarryPotter -f mkv HP_saga.m3u
    ```

3. **Create shuffled playlist with size filters:**

    ```bash
    mkpl -d "my_mp3_collection" "my_mp4_collection" -rs -z 2mb -A 4mb "my music.m3u"
    ```

4. **Exclude specific directories:**

    ```bash
    mkpl -d "my_mp3_collection" "my_mp4_collection" -r -s -e "my_mp3_collection/metallica" "my_mp3_collection/dk" -- "my music.m3u"
    ```

### Advanced Filtering

5. **Limit by track count:**

    ```bash
    mkpl -d "my_series/GOT" -m 15 "got_first_15.m3u"
    ```

6. **Filter by track number with regex:**

    ```bash
    mkpl -d "my_mp3_collection" -r -p "^[12]|[012]{2}" "my music.m3u"
    ```

7. **Filter by duration range:**

    ```bash
    mkpl -d "music_collection" -M 42 -X 300 "My new collection"
    ```

8. **Filter by BPM range:**

    ```bash
    mkpl -d "music_collection" -r -b 120 -B 140 "upbeat_tracks.m3u"
    ```

### File Management

9. **Add external files to playlist:**

    ```bash
    cd myalbum_special
    mkpl myalbum_special.m3u -F music_video.mp4 other_stuff/song1.mp3 other_stuff/song2.mp3
    ```

10. **Add remote file links:**

    ```bash
    mkpl -d "new_collection" -r "my music.m3u" -l http://192.168.1.123/mp3/song1.mp3 http://192.168.1.123/mp3/song2.mp4
    ```

11. **Merge playlists:**

    ```bash
    mkpl -d "Rock'n'Roll" -- "RockNRoll.m3u"
    mkpl -d "Hard Rock" -j "RockNRoll.m3u" -- "Rock.m3u"
    ```

### Metadata & Formatting

12. **Add playlist metadata:**

    ```bash
    mkpl -d "new_collection" -r "my music.m3u" -t "My Collection" -g "UTF-8" -I "new_collection/cover.jpg"
    ```

13. **Include `#EXTINF` metadata lines:**

    ```bash
    mkpl -d "my_mp3_collection" -r -N "my music.m3u"
    ```

14. **Sort by year, descending, with unique files:**

    ```bash
    mkpl -d "my_mp3_collection" -r -y -D -u "my music.m3u"
    ```

### Interactive & Utility

15. **Confirm each file interactively:**

    ```bash
    mkpl -d "my_mp3_collection" -r -R "my music.m3u"
    ```

16. **Split into separate playlists per directory:**

    ```bash
    mkpl -d "my_mp3_collection" -r -S "my music.m3u"
    ```

17. **Filter by metadata tag:**

    ```bash
    mkpl -d "my_mp3_collection" -r -Y artist "Metallica" "my music.m3u"
    ```

18. **Enable debug output and detailed errors:**

    ```bash
    mkpl -d "my_mp3_collection" -r -v -E "my music.m3u"
    ```

---

## Python Module Usage

The module exposes several helpers and data structures via `__all__`:

```python
from mkpl import (
    make_playlist,
    write_playlist,
    sort_playlist,
    Playlist,
    PlaylistEntry,
    PlaylistFilter,
)
```

### Core functions

- **`make_playlist(...)`** - Scans directories and builds the list of matching media files.
- **`write_playlist(...)`** - Serializes a `Playlist` object to an M3U file.
- **`sort_playlist(...)`** - Sorts playlist entries by a given key.

### Data structures (namedtuples)

| Name | Fields |
|---|---|
| `Playlist` | `files`, `ext`, `name`, `encoding` |
| `PlaylistEntry` | `file`, `image`, `extinf` |
| `PlaylistFilter` | `key`, `value` |
| `PlaylistExtensions` | `length`, `artist`, `title` |
| `FileTags` | `mp3`, `mp4`, `flac`, `wm` |

### Example

```python
from mkpl import make_playlist, write_playlist

playlist = make_playlist(directories=["/home/user/Music"])
write_playlist(playlist, "/home/user/out.m3u")
```

---

## Supported Formats

Formats are defined by three module-level sets: `AUDIO_FORMAT`, `VIDEO_FORMAT` and their union `FILE_FORMAT`.

**Audio:** `mp1`, `mp2`, `mp3`, `aac`, `ogg`, `wav`, `wma`, `m4a`, `m4b`, `aiff`, `flac`, `alac`, `opus`, `ape`, `webm`, `wv`, `tta`, `dsf`, `dff`, `mka`, `mid`, `midi`, `kar`, `spx`, `amr`

**Video:** `mp4`, `mp4v`, `m4v`, `avi`, `xvid`, `divx`, `mkv`, `mpeg`, `mpg`, `mov`, `wmv`, `flv`, `f4v`, `vob`, `asf`, `3gp`, `3g2`, `3gp2`, `ogv`, `ogm`, `webm`, `m2ts`, `mts`, `ts`, `m2v`, `rm`, `rmvb`, `mxf`

You can extend the accepted set at runtime through the `-i/--include` option or by adding to `FILE_FORMAT` when importing the module.

---

## Tag Filtering

The `TAG_FILTER` dictionary maps generic tag names to the correct key for each container format. This lets `mkpl` read the same logical field (`album`, `artist`, `genre`, `title`, `year`, `track`, `bpm`, `comment`, `publisher`) regardless of whether the file is MP3, MP4, FLAC or WMA.

| Field | MP3 | MP4 | FLAC | WMA |
|---|---|---|---|---|
| album | `TALB` | `©alb` | `album` | `WM/AlbumTitle` |
| artist | `TPE1` | `©ART` | `artist` | `WM/Artist` |
| genre | `TCON` | `©gen` | `genre` | `WM/Genre` |
| title | `TIT2` | `©nam` | `title` | `WM/Title` |
| year | `TDOR` | `©day` | `year` | `WM/Year` |
| track | `TRCK` | `trkn` | `tracknumber` | `WM/TrackNumber` |
| bpm | `TBPM` | `tmpo` | `bpm` | `WM/BeatsPerMinute` |
| comment | `COMM` | `tm©cmt` | `comment` | `WM/Description` |
| publisher | `TPUB` | `©pub` | `publisher` | `WM/Publisher` |

---

## How It Works

1. **Argument parsing** - `get_args()` builds the CLI using `argparse`, with mutually exclusive groups for media type, ordering and separators.
2. **Directory scan** - Each directory in `--directories` is walked recursively when `--recursive` is set; excluded directories are skipped.
3. **Format detection** - Files are matched against `FILE_FORMAT` (plus any `--include` additions) and filtered by `--audio` / `--video`.
4. **Filtering** - Inclusion and exclusion regexes, size limits, BPM range, length range and maximum track count are applied.
5. **Metadata extraction** - For supported containers, `mutagen` reads tags and duration to build `#EXTINF` lines.
6. **Ordering** - The track list is optionally shuffled and sorted by the chosen key.
7. **Writing** - The playlist is written with the chosen encoding, title, image and any remote links, or merged/appended into an existing playlist.

The `EXPLAIN_ERROR` global toggles verbose traceback output for debugging.

---

## Contributing

Contributions are welcome. Open an issue or pull request on the [GitHub repository](https://github.com/MatteoGuadrini/mkpl) to report bugs, suggest features or submit improvements.

---

## Open source

_mkpl_ is an open source project. Any contribute, It's welcome.

This program is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License** as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

The project uses **mutagen** for metadata handling and **tempcache** for caching, and follows the [M3U](https://en.wikipedia.org/wiki/M3U) playlist format specification.

**A great thanks**.

For donations, press this

For me

[![paypal](https://www.paypalobjects.com/en_US/i/btn/btn_donateCC_LG.gif)](https://www.paypal.me/guos)

For [Telethon](http://www.telethon.it/)

The Telethon Foundation is a non-profit organization recognized by the Ministry of University and Scientific and Technological Research.
They were born in 1990 to respond to the appeal of patients suffering from rare diseases.
Come today, we are organized to dare to listen to them and answers, every day of the year.

[Adopt the future](https://www.ioadottoilfuturo.it/)

## Acknowledgments

Special thanks to:

- **Mark Lutz** — _Learning Python_ and _Programming Python_ books
- **Kenneth Reitz & Tanya Schlusser** — _The Hitchhiker's Guide to Python_
- **Dane Hillard** — _Practices of the Python Pro_
- **My family** — For continuous support and inspiration

Thanks, Python!