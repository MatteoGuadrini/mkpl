#!/usr/bin/env python3
# -*- encoding: utf-8 -*-
# vim: se ts=4 et syn=python:

# created by: matteo.guadrini
# mkpl -- mkpl
#
#     Copyright (C) 2026 Matteo Guadrini <matteo.guadrini@hotmail.it>
#
#     This program is free software: you can redistribute it and/or modify
#     it under the terms of the GNU General Public License as published by
#     the Free Software Foundation, either version 3 of the License, or
#     (at your option) any later version.
#
#     This program is distributed in the hope that it will be useful,
#     but WITHOUT ANY WARRANTY; without even the implied warranty of
#     MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#     GNU General Public License for more details.
#
#     You should have received a copy of the GNU General Public License
#     along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""mkpl module. This is command line utility for playlist creation."""

# region imports
import argparse
import os.path
import re
import traceback
from collections import namedtuple
from filecmp import cmp
from itertools import islice, chain
from os.path import abspath, basename, exists, getctime, getsize, isdir, join, normpath
from pathlib import Path
from random import shuffle
from re import sub
from string import capwords, punctuation
from urllib import parse

from mutagen import File, MutagenError, id3, mp4, flac, _vorbis
from tempcache import TempCache
from pymediainfo import MediaInfo

# endregion

# region globals
AUDIO_FORMAT = {
    "mp1",
    "mp2",
    "mp3",
    "aac",
    "ogg",
    "wav",
    "wma",
    "m4a",
    "m4b",
    "aiff",
    "flac",
    "alac",
    "opus",
    "ape",
    "webm",
    "wv",
    "tta",
    "dsf",
    "dff",
    "mka",
    "mid",
    "midi",
    "kar",
    "spx",
    "amr",
}
VIDEO_FORMAT = {
    "mp4",
    "mp4v",
    "m4v",
    "avi",
    "xvid",
    "divx",
    "mkv",
    "mpeg",
    "mpg",
    "mov",
    "wmv",
    "flv",
    "f4v",
    "vob",
    "asf",
    "m4v",
    "3gp",
    "3g2",
    "3gp2",
    "ogv",
    "ogm",
    "webm",
    "m2ts",
    "mts",
    "ts",
    "m2v",
    "rm",
    "rmvb",
    "mxf",
}
FILE_FORMAT = AUDIO_FORMAT.union(VIDEO_FORMAT)
EXPLAIN_ERROR = False
__version__ = "1.29.0"
__all__ = [
    "make_playlist",
    "write_playlist",
    "sort_playlist",
    "Playlist",
    "PlaylistEntry",
    "PlaylistFilter",
]

Playlist = namedtuple(
    "Playlist", ("files", "ext", "name", "encoding"), defaults=([], False, False, False)
)

PlaylistEntry = namedtuple(
    "PlaylistEntry", ("file", "image", "extinf"), defaults=(None, False, False)
)

PlaylistFilter = namedtuple("PlaylistFilter", ("key", "value"))

PlaylistExtensions = namedtuple("PlaylistExtensions", ("length", "artist", "title"))

FileTags = namedtuple(
    "FileTags", ("mp3", "mp4", "flac", "wm"), defaults=(None, None, None, None)
)

TAG_FILTER = {
    "album": FileTags(mp3="TALB", mp4="\xa9alb", flac="album", wm="WM/AlbumTitle"),
    "artist": FileTags(mp3="TPE1", mp4="\xa9ART", flac="artist", wm="WM/Artist"),
    "genre": FileTags(mp3="TCON", mp4="\xa9gen", flac="genre", wm="WM/Genre"),
    "title": FileTags(mp3="TIT2", mp4="\xa9nam", flac="title", wm="WM/Title"),
    "year": FileTags(mp3="TDOR", mp4="\xa9day", flac="year", wm="WM/Year"),
    "track": FileTags(mp3="TRCK", mp4="trkn", flac="tracknumber", wm="WM/TrackNumber"),
    "bpm": FileTags(mp3="TBPM", mp4="tmpo", flac="bpm", wm="WM/BeatsPerMinute"),
    "comment": FileTags(
        mp3="COMM", mp4="tm\xa9cmt", flac="comment", wm="WM/Description"
    ),
    "publisher": FileTags(
        mp3="TPUB", mp4="\xa9pub", flac="publisher", wm="WM/Publisher"
    ),
}

# endregion


# region functions
def get_args():
    """Get command-line arguments"""

    global FILE_FORMAT, EXPLAIN_ERROR

    parser = argparse.ArgumentParser(
        description="Command line tool to create playlist files in M3U format.",
        epilog="See latest release from https://github.com/MatteoGuadrini/mkpl",
    )
    orderby_group = parser.add_mutually_exclusive_group()
    separator_group = parser.add_mutually_exclusive_group()
    media_group = parser.add_mutually_exclusive_group()

    parser.add_argument(
        "playlist",
        help="Playlist file",
        type=str,
        default=os.path.join(os.getcwd(), os.path.split(os.getcwd())[1]),
        nargs=argparse.OPTIONAL,
    )
    media_group.add_argument(
        "-Q", "--audio", help="Include only audio files", action="store_true"
    )
    media_group.add_argument(
        "-W", "--video", help="Include only video files", action="store_true"
    )
    parser.add_argument("-v", "--verbose", help="Enable verbosity", action="store_true")
    parser.add_argument(
        "-V", "--version", help="Print version", action="version", version=__version__
    )
    parser.add_argument(
        "-d",
        "--directories",
        help="Directories that contains multimedia file",
        nargs=argparse.ONE_OR_MORE,
        default=[Path(".")],
    )
    parser.add_argument(
        "-e",
        "--exclude-dirs",
        help="Exclude directory paths",
        nargs=argparse.ONE_OR_MORE,
        default=[],
    )
    parser.add_argument(
        "-i",
        "--include",
        help="Include other file format",
        nargs=argparse.ONE_OR_MORE,
        metavar="FORMAT",
    )
    parser.add_argument(
        "-p",
        "--pattern",
        help="Regular expression inclusion pattern",
        default=None,
        nargs=argparse.ONE_OR_MORE,
        action="append",
    )
    parser.add_argument(
        "-P",
        "--exclude-pattern",
        help="Regular expression exclusion pattern",
        default=None,
        nargs=argparse.ONE_OR_MORE,
        action="append",
    )
    parser.add_argument(
        "-f",
        "--format",
        help="Select only a file format",
        type=str,
        choices=FILE_FORMAT,
    )
    parser.add_argument(
        "-b",
        "--bpm",
        help="Minimum beats per minute",
        metavar="BPM",
        type=int,
    )
    parser.add_argument(
        "-B",
        "--max-bpm",
        help="Maximum beats per minute",
        metavar="BPM",
        type=int,
    )
    parser.add_argument(
        "-z",
        "--size",
        help="Minimum size (bytes, kb, mb, ...)",
        default="0",
        metavar="BYTES",
    )
    parser.add_argument(
        "-A",
        "--max-size",
        help="Maximum size (bytes, kb, mb, ...)",
        default="0",
        metavar="BYTES",
    )
    parser.add_argument(
        "-m",
        "--max-tracks",
        help="Maximum number of tracks",
        type=int,
        default=None,
        metavar="NUMBER",
    )
    parser.add_argument("-t", "--title", help="Playlist title", default=None)
    parser.add_argument(
        "-g",
        "--encoding",
        help="Text encoding",
        choices=("UTF-8", "ASCII", "UNICODE"),
        default=None,
    )
    parser.add_argument("-I", "--image", help="Playlist image", default=None)
    parser.add_argument(
        "-l",
        "--link",
        help="Add remote file links",
        nargs=argparse.ONE_OR_MORE,
        metavar="HTTP_LINK",
        default=[],
    )
    parser.add_argument(
        "-F",
        "--file",
        help="Add file",
        nargs=argparse.ONE_OR_MORE,
        default=[],
    )
    parser.add_argument(
        "-j",
        "--join",
        help="Join one or more other playlist files",
        nargs=argparse.ONE_OR_MORE,
        metavar="PLAYLISTS",
        default=[],
    )
    parser.add_argument(
        "-M", "--length", help="Minimum length", default=0, metavar="SECONDS", type=int
    )
    parser.add_argument(
        "-X",
        "--max-length",
        help="Maximum length",
        default=0,
        metavar="SECONDS",
        type=int,
    )
    parser.add_argument(
        "-r", "--recursive", help="Recursive search", action="store_true"
    )
    parser.add_argument(
        "-a", "--absolute", help="Absolute file name", action="store_true"
    )
    parser.add_argument(
        "-u",
        "--unique",
        help="The same files are not placed in the playlist",
        action="store_true",
    )
    parser.add_argument(
        "-c",
        "--append",
        help="Continue playlist instead of override it",
        action="store_true",
    )
    separator_group.add_argument(
        "-w", "--windows", help="Windows style folder separator", action="store_true"
    )
    separator_group.add_argument(
        "-x", "--unix", help="Unix style folder separator", action="store_true"
    )
    parser.add_argument(
        "-S", "--split", help="Split playlist by directories", action="store_true"
    )
    parser.add_argument(
        "-R",
        "--interactive",
        help="Asks each file for confirmation",
        action="store_true",
    )
    parser.add_argument(
        "-N",
        "--add-info",
        help="Add file information to playlist. See EXTINF attribute",
        action="store_true",
    )
    parser.add_argument(
        "-K",
        "--add-info-interactive",
        help="Add file information to playlist, interactive. See EXTINF attribute",
        action="store_true",
    )
    parser.add_argument(
        "-C", "--count", help="Count elements into playlist", action="store_true"
    )
    parser.add_argument(
        "-E",
        "--explain-error",
        help="Explain error with traceback",
        action="store_true",
    )
    parser.add_argument(
        "-Y",
        "--filter",
        action="append",
        help="Filter file by 'key' and 'value'",
        metavar="KEY=VALUE",
        nargs=argparse.ONE_OR_MORE,
    )
    orderby_group.add_argument(
        "-s", "--shuffle", help="Casual order", action="store_true"
    )
    orderby_group.add_argument(
        "-o", "--orderby-name", help="Order playlist files by name", action="store_true"
    )
    orderby_group.add_argument(
        "-O", "--orderby-date", help="Order playlist files by date", action="store_true"
    )
    orderby_group.add_argument(
        "-T",
        "--orderby-track",
        help="Order playlist files by track",
        action="store_true",
    )
    orderby_group.add_argument(
        "-y",
        "--orderby-year",
        help="Order playlist files by year",
        action="store_true",
    )
    orderby_group.add_argument(
        "-Z",
        "--orderby-size",
        help="Order playlist files by size",
        action="store_true",
    )
    orderby_group.add_argument(
        "-G",
        "--orderby-bpm",
        help="Order playlist files by BPM",
        action="store_true",
    )
    orderby_group.add_argument(
        "-L",
        "--orderby-length",
        help="Order playlist files by length",
        action="store_true",
    )
    orderby_group.add_argument(
        "-H",
        "--orderby-publisher",
        help="Order playlist files by publisher",
        action="store_true",
    )
    parser.add_argument(
        "-U",
        "--url-chars",
        help="Substitute some chars with URL Encoding (Percent Encoding)",
        action="store_true",
    )
    parser.add_argument(
        "-n",
        "--cache",
        help="Cache playlist results",
        type=int,
        metavar="SECONDS",
    )
    parser.add_argument(
        "-D",
        "--descending",
        help="Descending order",
        action="store_true",
    )
    parser.add_argument(
        "-k",
        "--other-playlists",
        help="Include other playlist files",
        nargs=argparse.ONE_OR_MORE,
        metavar="PLAYLISTS",
        default=[],
    )

    arguments = parser.parse_args()

    # Check explain error
    if arguments.explain_error:
        EXPLAIN_ERROR = True

    # Check audio/video format
    if arguments.audio:
        FILE_FORMAT = AUDIO_FORMAT
    elif arguments.video:
        FILE_FORMAT = VIDEO_FORMAT

    # Check extension of playlist file
    if not arguments.playlist.endswith(".m3u"):
        if arguments.encoding == "UNICODE":
            if not arguments.playlist.endswith(".m3u8"):
                arguments.playlist += ".m3u8"
        else:
            arguments.playlist += ".m3u"

    # Check if playlist is not a directory
    if isdir(arguments.playlist):
        parser.error(f"{arguments.playlist} is a directory")

    # Open playlist file
    arguments.open_mode = "at+" if arguments.append else "wt"
    arguments.enabled_extensions = (
        True
        if any(
            (arguments.title, arguments.encoding, arguments.image, arguments.add_info)
        )
        else False
    )
    arguments.enabled_title = True if arguments.title else False
    arguments.enabled_encoding = True if arguments.encoding else False
    # Verify extension attribute in append mode
    if arguments.append:
        with open(arguments.playlist, mode=arguments.open_mode) as opened_playlist:
            opened_playlist.seek(0)
            first_three_lines = list(islice(opened_playlist, 3))
            for line in first_three_lines:
                if "#EXTM3U" in line:
                    arguments.enabled_extensions = True
                if "#PLAYLIST" in line:
                    arguments.enabled_title = True
                if "#EXTENC" in line:
                    arguments.enabled_encoding = True
            # Check if extensions are disabled and image is specified
            if getsize(arguments.playlist) > 0:
                if not arguments.enabled_extensions and arguments.image:
                    print(
                        f"warning: image {arguments.image} has not "
                        "been set because the extension flag"
                        " is not present in the playlist"
                    )
                    arguments.image = None

    # Check if image file exists
    if arguments.image:
        if not exists(arguments.image):
            parser.error(f"image file {arguments.image} does not exist")

    # Extend files format
    if arguments.include:
        FILE_FORMAT.update(
            set([fmt.strip("*").strip(".") for fmt in arguments.include])
        )

    # Select only one format
    if arguments.format:
        FILE_FORMAT = {arguments.format.strip("*").strip(".")}

    # Convert size string into number
    arguments.size = human_size_to_byte(arguments.size)
    arguments.max_size = human_size_to_byte(arguments.max_size)

    # Check link argument if it is a valid link
    if arguments.link:
        arguments.link = [
            link for link in arguments.link if re.match("https?://", link)
        ]

    # Check if other files exists
    if arguments.file:
        arguments.file = [f for f in arguments.file if os.path.exists(f)]

    # Check min-max length
    if arguments.length and arguments.length == arguments.max_length:
        parser.error("minimum and maximum length must not has the same values")
    elif arguments.max_length and arguments.length >= arguments.max_length:
        parser.error("minimum length is upper of maximum length")

    # Check patterns
    if arguments.pattern:
        arguments.pattern = list(chain.from_iterable(arguments.pattern))

    # Check exclude patterns
    if arguments.exclude_pattern:
        arguments.exclude_pattern = list(chain.from_iterable(arguments.exclude_pattern))

    # Check filter
    if arguments.filter:
        arguments.filter = [
            get_filter(f)
            for filter_ in arguments.filter
            for f in filter_
            if validate_filter(get_filter(f))
        ]
    # Check if add-info and add-info-interactive are both enabled
    if not arguments.add_info and arguments.add_info_interactive:
        print(
            "warning: add-info-interactive is enabled but add-info is disabled; add-info-interactive will be ignored"
        )

    # Check timeout for cache
    if arguments.cache and arguments.cache <= 0:
        parser.error("cache timeout must be greater than zero")

    return arguments


def human_size_to_byte(size):
    """Convert human size into bytes

    :param size: size string
    :return: int
    """
    size_name = ("b", "kb", "mb", "gb", "tb", "pb", "eb", "zb", "yb")
    size_parts = re.search("([0-9]+) ?([a-zA-Z]+)?", size)
    num, unit = int(size_parts[1]), size_parts[2]
    if unit:
        unit = unit.lower()
        unit = unit if "b" in unit else unit + "b"
        idx = size_name.index(unit)
        factor = 1024**idx
        size_bytes = num * factor
    else:
        size_bytes = num
    return size_bytes


def confirm(file, default="y"):
    """Ask user to enter Y or N (case-insensitive)

    :file: file to add into playlist
    :default: default answer
    :return: True if the answer is Y.
    :rtype: bool
    """
    printed_message = "Add file {0} to playlist".format(file)
    artist = get_tag(file, tag_type(file, "artist"), "")
    title = get_tag(file, tag_type(file, "title"), "")
    if artist and title:
        printed_message += " ({0} - {1})".format(artist, title)
    printed_message += "? {0}:".format("[Y/n]" if default == "y" else "[y/N]")
    while (answer := input(printed_message).lower()) not in ("y", "n"):
        # Check if similar word
        if answer in ("yes", "ye", "yep", "yeah"):
            answer = "y"
            break
        elif answer in ("no", "nop", "nope"):
            answer = "n"
            break
        # Check if default
        if not answer:
            answer = default
            break
    return answer == "y"


def file_in_playlist(playlist: Playlist, file, root=None):
    """Check if file is in the playlist"""
    for f in playlist.files:
        # Get string path
        f = f.file
        # Skip extended tags
        if f.startswith("#"):
            continue
        # Check if absolute path in playlist
        if root:
            f = join(root, f)
        # Make standard the path
        f = unix_to_dos(f, viceversa=True)
        # Compare two files
        if cmp(f, file):
            return True
    return False


def join_playlist(playlist: Playlist, *others):
    """Join current playlist with others"""
    for file in others:
        try:
            # Open playlist, remove extensions and extend current playlist file
            lines = open(file).readlines()
            playlist.files.extend(
                [
                    PlaylistEntry(line.rstrip())
                    for line in lines
                    if not line.startswith("#")
                ]
            )
        except FileNotFoundError:
            print(f"warning: {file} file not found")
        except OSError as error:
            print(f"warning: {file} generated error: {error}")


def url_chars(file):
    """URL encoding converts characters into a format that can be transmitted over the Internet."""
    return parse.quote(file, safe="/")


def report_issue(exc, tb=False):
    """Report issue"""
    print(
        "error: {0} on line {1}, with error {2}".format(
            type(exc).__name__, exc.__traceback__.tb_lineno, str(exc)
        )
    )
    if tb:
        traceback.print_exc()
    exit(1)


def open_multimedia_file(path):
    """Open multimedia file

    :param path: multimedia file to open
    """
    global AUDIO_FORMAT

    ext = os.path.splitext(path)[1].replace(".", "").lower()
    file = None
    if ext.lower() in AUDIO_FORMAT:
        try:
            file = File(path)
        except MutagenError:
            print(f"warning: file '{path}' loading failed")
        return file
    else:
        file = MediaInfo.parse(path)
    return file


def get_playlist_file(file):
    """Get file path from playlist entry"""
    if isinstance(file, PlaylistEntry):
        return file.file
    return file


def get_track(file: PlaylistEntry):
    """Get file by track for sort"""
    path = get_playlist_file(file)
    tag = tag_type(path, "track")
    tags = get_tag(path, tag, "0")
    for sep in ("/", ",", "-", " ", ".", "_", ":", ";", "|", "\\"):
        if sep in tags:
            tags = tags.split(sep)[0].strip(punctuation)
            break
    return int(tags) if tags.isdecimal() else 0


def get_title(file: PlaylistEntry):
    """Get file by title for sort"""
    path = get_playlist_file(file)
    tag = tag_type(path, "title")
    tags = get_tag(path, tag, "")
    return tags


def get_year(file: PlaylistEntry):
    """Get file by year for sort"""
    path = get_playlist_file(file)
    tag = tag_type(path, "year")
    tags = get_tag(path, tag, "0000")
    return tags


def get_length(file):
    """Get file by length for sort"""
    file = open_multimedia_file(get_playlist_file(file))
    if file and hasattr(file, "info"):
        return file.info.length if hasattr(file.info, "length") else 0.1
    elif file and hasattr(file, "tracks"):
        for track in file.tracks:
            if hasattr(track, "duration") and track.duration:
                return track.duration / 1000
    return 0.1


def get_ctime(file: PlaylistEntry):
    """Get file by creation time for sort"""
    file = get_playlist_file(file)
    if os.path.exists(file):
        return getctime(file)
    return 0


def get_size(file: PlaylistEntry):
    """Get file by size for sort"""
    file = get_playlist_file(file)
    if os.path.exists(file):
        return os.path.getsize(file)
    return 0


def get_bpm(file):
    """Get file by BPM"""
    path = get_playlist_file(file)
    tag = tag_type(path, "bpm")
    tags = get_tag(path, tag, "0")
    return int(tags) if tags.isdecimal() else 0


def get_publisher(file):
    """Get file by publisher"""
    path = get_playlist_file(file)
    tag = tag_type(path, "publisher")
    tags = get_tag(path, tag)
    return tags.lower() if tags else ""


def find_pattern(pattern, path):
    """Find patter in a file and tags"""
    pattern = re.compile(pattern)
    # Check pattern into filename
    if pattern.findall(path):
        return True
    # Check type of file
    tag = tag_type(path, "title")
    # Check supports of tags add compiled pattern
    title = get_tag(path, tag)
    if title and pattern.findall(title):
        return True
    return False


def vprint(verbose, *messages):
    """Verbose print"""
    if verbose:
        print("debug:", *messages)


def unix_to_dos(path, viceversa=False):
    """Substitute folder separator with windows separator

    :param path: path to substitute folder separator
    :param viceversa: dos to unix
    """
    if viceversa:
        old_sep = r"\\"
        new_sep = "/"
    else:
        old_sep = "/"
        new_sep = r"\\"
    return sub(old_sep, new_sep, path)


def escape_newlines(string: str):
    """Escape newline character"""
    return string.replace("\n", "\\n")


def get_filter(filter_: str) -> PlaylistFilter:
    """Get filter from string

    :param filter: filter string format, ex. key=value
    :return: PlaylistFilter
    """
    if "=" not in filter_:
        print(f"warning: '{filter_}' is not a valid filter; valid form is 'key=value'")
        return PlaylistFilter(filter_, None)
    key, value = filter_.split("=", maxsplit=1)
    return PlaylistFilter(
        key.replace("'", "").replace('"', "").lower(),
        value.replace("'", "").replace('"', "").lower(),
    )


def validate_filter(playlist_filter: PlaylistFilter) -> bool:
    """Validate PlaylistFilter object

    :param playlist_filter: PlaylistFilter object
    :return: bool
    """
    ret = True
    if playlist_filter.key not in TAG_FILTER:
        print(
            f"warning: '{playlist_filter.key}' is not a valid key for filter; valid keys are {', '.join(TAG_FILTER.keys())}"
        )
        ret = False
    return ret


def check_filter(file, playlist_filter: PlaylistFilter) -> bool:
    """Check if file match filter

    :param file: multimedia file
    :param playlist_filter: PlaylistFilter object
    :return: bool
    """
    ret = False
    # Check supports of tags
    tag = tag_type(file, playlist_filter.key)
    tags = get_tag(file, tag)
    # Return True if filter match
    if tags and re.match(playlist_filter.value, tags, re.IGNORECASE):
        ret = True
    return ret


def tag_type(file, tag):
    """Get type of tags of multimedia file

    :param file: multimedia file
    :param tag: tag of multimedia file
    :return: type of tags
    """
    file = open_multimedia_file(file)
    tag_value = TAG_FILTER.get(tag, None)
    if file and hasattr(file, "tags"):
        if isinstance(file.tags, id3.ID3Tags):
            tag_value = tag_value.mp3 if tag_value else None
        elif isinstance(file.tags, mp4.MP4Tags):
            tag_value = tag_value.mp4 if tag_value else None
        elif isinstance(file.tags, (flac.VCFLACDict, _vorbis.VCommentDict)):
            tag_value = tag_value.flac if tag_value else None
    return tag_value


def get_tag(file, tag, default=None) -> str:
    """Get tag of multimedia file

    :param file: multimedia file
    :param tag: string tag of ID3, MP4 or VorbisComment-like tags
    :param default: default value to return
    :return: str
    """
    global AUDIO_FORMAT

    def is_list_or_tuple(tags):
        if isinstance(tags, (list, tuple)):
            return tags[0]
        else:
            return tags

    ext = os.path.splitext(file)[1].replace(".", "").lower()
    if ext in AUDIO_FORMAT:
        path = file
        file = open_multimedia_file(path)
        if not file or not hasattr(file, "tags") or tag is None:
            return default
        tags = file.tags.get(tag, default)
        if isinstance(file.tags, id3.ID3Tags):
            ret = tags.text[0] if hasattr(tags, "text") and tags.text else default
        else:
            ret = is_list_or_tuple(tags) if tags else default
        return str(ret)
    else:
        return default


def make_extinf(file, interactive=False):
    """Compose EXTINF attribute"""
    # String format EXTINF attribute: %seconds%,"%artist% - %title%"
    extinf_str = "{},{} - {}"
    # Check type of file
    path = file
    file = open_multimedia_file(path)
    length = (
        int(file.info.length)
        if file and hasattr(file, "info") and hasattr(file.info, "length")
        else -1
    )
    if interactive:
        # Ask user for EXTINF attribute
        print(f"File: {path}")
        last_artist = getattr(make_extinf, "last_artist", "")
        artist = input(f"Enter artist name [{last_artist}]: ").strip() or last_artist
        title = input("Enter title name: ").strip()
        extensions = PlaylistExtensions(length, artist, title)
        if artist:
            make_extinf.last_artist = artist
    else:
        if not file or not hasattr(file, "info"):
            return extinf_str.format(-1, "N/A", "N/A")
        artist = tag_type(path, "artist")
        title = tag_type(path, "title")
        artist_tags = (
            get_tag(path, artist, "")
            or Path(path).parent.name.replace("_", " ").replace("-", " ")
            or "N/A"
        )
        title_tags = (
            get_tag(path, title, "")
            or Path(path).stem.replace("_", " ").replace("-", " ")
            or "N/A"
        )
        extensions = PlaylistExtensions(length, artist_tags, title_tags)
    return extinf_str.format(
        extensions.length, extensions.artist, extensions.title
    ).replace("\n", " ")


def write_playlist(
    playlist_file: str,
    open_mode: str,
    playlist: Playlist,
    max_tracks: int = None,
):
    """Write Playlist object to a file

    :param playlist_file: path of playlist file
    :param open_mode: open mode of playlist file ('wt' or 'at+')
    :param playlist: Playlist object (see make_playlist function)
    :param max_tracks: maximum number of tracks to write, defaults to None
    """
    encoding = playlist.encoding if playlist.encoding else None
    with open(
        playlist_file,
        mode=open_mode,
        encoding="UTF-8" if encoding == "UNICODE" else encoding,
        errors="ignore",
    ) as pl:
        # Enable playlist extension
        if playlist.ext:
            pl.write("#EXTM3U\n")
            if playlist.name:
                pl.write(f"#PLAYLIST:{capwords(playlist.name)}\n")
            if playlist.encoding:
                pl.write(f"#EXTENC:{playlist.encoding}\n")
        for file in playlist.files[:max_tracks]:
            if file.image:
                pl.write(f"#EXTIMG:{file.image}\n")
            if file.extinf:
                pl.write(f"#EXTINF:{file.extinf}\n")
            pl.write(file.file + "\n")


def sort_playlist(
    playlist: Playlist,
    sortby_name=False,
    sortby_date=False,
    sortby_track=False,
    sortby_year=False,
    sortby_size=False,
    sortby_length=False,
    sortby_shuffle=False,
    sortby_bpm=False,
    sortby_publisher=False,
    descending=False,
):
    """Sort playlist files

    :param sortby_name: sort by name, defaults to False
    :param sortby_date: sort by date, defaults to False
    :param sortby_track: sort by track, defaults to False
    :param sortby_year: sort by year, defaults to False
    :param sortby_size: sort by size, defaults to False
    :param sortby_length: sort by length, defaults to False
    :param sortby_shuffle: shuffle files, defaults to False
    :param sortby_bpm: sort by BPM, defaults to False
    :param sortby_publisher: sort by publisher, defaults to False
    :param descending: sort in descending order, defaults to False
    """
    if sortby_name:
        playlist.files.sort(
            key=lambda x: get_title(x).lower() or get_playlist_file(x).lower(),
            reverse=descending,
        )
    elif sortby_date:
        playlist.files.sort(key=get_ctime, reverse=descending)
    elif sortby_track:
        playlist.files.sort(key=get_track, reverse=descending)
    elif sortby_year:
        playlist.files.sort(key=get_year, reverse=descending)
    elif sortby_size:
        playlist.files.sort(key=get_size, reverse=descending)
    elif sortby_length:
        playlist.files.sort(key=get_length, reverse=descending)
    elif sortby_shuffle:
        shuffle(playlist.files)
    elif sortby_bpm:
        playlist.files.sort(key=get_bpm, reverse=descending)
    elif sortby_publisher:
        playlist.files.sort(key=get_publisher, reverse=descending)


def make_playlist(
    directories,
    file_formats,
    extension=False,
    title=False,
    encoding=False,
    pattern=False,
    image=False,
    infos=False,
    interactive_infos=False,
    exclude_pattern=None,
    recursive=False,
    exclude_dirs=None,
    unique=False,
    absolute=False,
    min_bpm=0,
    max_bpm=0,
    min_size=0,
    max_size=0,
    min_length=0,
    max_length=0,
    url_char=False,
    windows=False,
    unix=False,
    interactive=False,
    links=None,
    other_files=None,
    filters=None,
    other_playlists=None,
    verbose=False,
):
    """Make playlist object

    :param directories: list of directories
    :param file_formats: iterable of formats
    :param extension: enable M3U extension, defaults to False
    :param title: add title of playlist, defaults to False
    :param encoding: encoding of playlist, defaults to False
    :param pattern: regular expression pattern to filter files, defaults to False
    :param image: image of playlist, defaults to False
    :param infos: additional info of files, defaults to False
    :param interactive_infos: interactive mode for adding info, defaults to False
    :param exclude_pattern: list of path to exlude, defaults to None
    :param recursive: recursively search directories, defaults to False
    :param exclude_dirs: list of directories to exclude, defaults to None
    :param unique: keep only unique files, defaults to False
    :param absolute: use absolute paths, defaults to False
    :param min_bpm: minimum BPM, defaults to 0
    :param max_bpm: maximum BPM, defaults to 0
    :param min_size: minimum file size, defaults to 0
    :param max_size: maximum file size, defaults to 0
    :param min_length: minimum file length, defaults to 0
    :param max_length: maximum file length, defaults to 0
    :param url_char: encode URL characters, defaults to False
    :param windows: force to use Windows path separator, defaults to False
    :param unix: force to use Unix path separator, defaults to False
    :param interactive: interactive mode, defaults to False
    :param links: add additional links to playlist (http or https), defaults to None
    :param other_files: add additional files to playlist, defaults to None
    :param filters: filter by meatadata file attributes (year, title, genre, album, artist), defaults to None
    :param other_playlists: other playlists to include, defaults to None
    :param verbose: enable verbosity, defaults to False
    :return: Playlist object
    """
    filelist = Playlist([], extension, title, encoding)
    exclude_dirs = [] if exclude_dirs is None else exclude_dirs
    other_files = [] if other_files is None else other_files
    other_playlists = [] if other_playlists is None else other_playlists
    filters = [] if filters is None else filters
    # Add other playlists
    if other_playlists:
        join_playlist(filelist, *other_playlists)
    # Process directories
    for directory in directories:
        # Check if directory exists
        if not exists(directory):
            print(f"warning: {directory} does not exists")
            continue
        # Check if is a directory
        if not isdir(directory):
            print(f"warning: {directory} is not a directory")
            continue
        # Build a Path object
        path = Path(directory)
        root = path.parent
        vprint(
            verbose,
            f"current directory={path}, root={root}, exclude={','.join(exclude_dirs)}",
        )
        for fmt in file_formats:
            # Check recursive
            folder = "**/*" if recursive else "*"
            files = path.glob(folder + f".{fmt}", case_sensitive=False)
            # Process found files
            for file in files:
                # Get size of file
                size = file.stat().st_size
                # Check absolute file names
                file = str(file.resolve()) if absolute else str(file)
                # Check file match pattern
                if pattern:
                    # Check re pattern
                    for regexp in pattern:
                        vprint(verbose, f"check pattern {regexp} in file {file}")
                        if find_pattern(regexp, file):
                            break
                    else:
                        continue
                if exclude_pattern:
                    exclude_pattern_matched = False
                    # Check re pattern
                    for regexp in exclude_pattern:
                        vprint(
                            verbose, f"check exclude pattern {regexp} in file {file}"
                        )
                        if find_pattern(regexp, file):
                            exclude_pattern_matched = True
                            break
                    if exclude_pattern_matched:
                        continue
                # Check if in exclude dirs
                if any([e_path in file for e_path in exclude_dirs]):
                    continue
                # Check filters
                if filters:
                    for filter_ in filters:
                        vprint(verbose, f"check filter {filter_} in file {file}")
                        if check_filter(file, filter_):
                            break
                    else:
                        continue
                # Check if file is in playlist
                if unique:
                    vprint(verbose, f"check if file {file} is unique in playlist")
                    if file_in_playlist(
                        filelist, file, root=root if not absolute else None
                    ):
                        continue
                # Check minimum BPM
                if min_bpm and get_bpm(file) <= min_bpm:
                    vprint(
                        verbose, f"skip file {file} because BPM is lower than {min_bpm}"
                    )
                    continue
                # Check maximum BPM
                if max_bpm and get_bpm(file) >= max_bpm:
                    vprint(
                        verbose,
                        f"skip file {file} because BPM is higher than {max_bpm}",
                    )
                    continue
                # Check minimum file size
                if min_size and size <= min_size:
                    vprint(
                        verbose,
                        f"skip file {file} because size is smaller than {min_size}",
                    )
                    continue
                # Check maximum file size
                if max_size and size >= max_size:
                    vprint(
                        verbose,
                        f"skip file {file} because size is larger than {max_size}",
                    )
                    continue
                # Check minimum length
                if min_length and get_length(file) <= min_length:
                    vprint(
                        verbose,
                        f"skip file {file} because length is shorter than {min_length}",
                    )
                    continue
                # Check maximum length
                if max_length and get_length(file) >= max_length:
                    vprint(
                        verbose,
                        f"skip file {file} because length is longer than {max_length}",
                    )
                    continue
                if interactive:
                    if not confirm(file):
                        continue
                # Substitute with Windows separator
                if windows:
                    vprint(
                        verbose,
                        f"substitute folder separator with Windows style for file {file}",
                    )
                    file = unix_to_dos(file)
                # Substitute with Unix separator
                elif unix:
                    vprint(
                        verbose,
                        f"substitute folder separator with Unix style for file {file}",
                    )
                    file = unix_to_dos(file, viceversa=True)
                # URL chars
                if url_char:
                    vprint(verbose, f"substitute URL chars for file {file}")
                    file = url_chars(file)
                # Normalize file path
                file = escape_newlines(file)
                # Append entry file into playlist
                entry = PlaylistEntry(
                    file,
                    image,
                    make_extinf(file, interactive=interactive_infos)
                    if infos
                    else infos,
                )
                filelist.files.append(entry)
                vprint(verbose, f"add multimedia file {file}")
    # Add link
    if links:
        vprint(verbose, f"add links {','.join(links)}")
        filelist.files.extend(
            [
                PlaylistEntry(
                    link,
                    image,
                    False,
                )
                for link in links
            ]
        )
    # Add other files
    if other_files:
        vprint(verbose, f"add other files {','.join(other_files)}")
        filelist.files.extend(
            [
                PlaylistEntry(
                    other_file,
                    image,
                    make_extinf(other_file, interactive=interactive_infos)
                    if infos
                    else infos,
                )
                for other_file in other_files
            ]
        )
    return filelist


def main_cli():
    """Make a playlist file"""

    args = get_args()
    vprint(
        args.verbose,
        f"formats={FILE_FORMAT}, recursive={args.recursive}, "
        f"pattern={args.pattern}, split={args.split}",
    )
    # If cache has been specified, wrap make_playlist function
    if args.cache:
        cache = TempCache("mkpl", max_age=args.cache)
        vprint(args.verbose, f"use cache {cache.path}")
        # Clean the cache
        cache.clear_items()
        fn_make_playlist = cache.wrap(make_playlist)
    else:
        fn_make_playlist = make_playlist
    if args.split:
        vprint(args.verbose, f"use split mode, directories={args.directories}")
        for directory in args.directories:
            vprint(args.verbose, f"make playlist for directory {directory}")
            playlist_name = basename(normpath(abspath(directory)))
            # Make multimedia list
            playlist = fn_make_playlist(
                [directory],
                FILE_FORMAT,
                pattern=args.pattern,
                exclude_pattern=args.exclude_pattern,
                extension=args.enabled_extensions,
                title=capwords(
                    str(
                        directory
                        if directory != "."
                        else abspath(directory).replace("/", " ").replace("\\", " ")
                    )
                ),
                encoding=args.encoding,
                image=args.image,
                infos=args.add_info,
                interactive_infos=args.add_info_interactive,
                recursive=args.recursive,
                exclude_dirs=args.exclude_dirs,
                unique=args.unique,
                absolute=args.absolute,
                min_bpm=args.bpm,
                max_bpm=args.max_bpm,
                min_size=args.size,
                max_size=args.max_size,
                min_length=args.length,
                max_length=args.max_length,
                url_char=args.url_chars,
                windows=args.windows,
                unix=args.unix,
                interactive=args.interactive,
                links=args.link,
                other_files=args.file,
                filters=args.filter,
                other_playlists=args.other_playlists,
                verbose=args.verbose,
            )
            if playlist.files:
                vprint(args.verbose, f"write playlist {playlist_name}")
                # Write playlist to file
                extension = ".m3u" if args.encoding != "UNICODE" else ".m3u8"
                write_playlist(playlist_name + extension, args.open_mode, playlist)
    # Make multimedia list
    playlist = fn_make_playlist(
        args.directories,
        FILE_FORMAT,
        pattern=args.pattern,
        exclude_pattern=args.exclude_pattern,
        extension=args.enabled_extensions,
        title=args.title,
        encoding=args.encoding,
        image=args.image,
        infos=args.add_info,
        interactive_infos=args.add_info_interactive,
        recursive=args.recursive,
        exclude_dirs=args.exclude_dirs,
        unique=args.unique,
        absolute=args.absolute,
        min_bpm=args.bpm,
        max_bpm=args.max_bpm,
        min_size=args.size,
        max_size=args.max_size,
        min_length=args.length,
        max_length=args.max_length,
        url_char=args.url_chars,
        windows=args.windows,
        unix=args.unix,
        interactive=args.interactive,
        links=args.link,
        other_files=args.file,
        filters=args.filter,
        other_playlists=args.other_playlists,
        verbose=args.verbose,
    )

    # Join other playlist files
    if args.join:
        join_playlist(playlist, *args.join)

    if playlist.files:
        # Sort playlist files
        if any(
            [
                args.orderby_name,
                args.orderby_date,
                args.orderby_track,
                args.orderby_year,
                args.orderby_size,
                args.orderby_length,
                args.shuffle,
                args.orderby_bpm,
                args.orderby_publisher,
            ]
        ):
            vprint(args.verbose, f"sort playlist files={len(playlist.files)}")
            sort_playlist(
                playlist,
                sortby_name=args.orderby_name,
                sortby_date=args.orderby_date,
                sortby_track=args.orderby_track,
                sortby_year=args.orderby_year,
                sortby_size=args.orderby_size,
                sortby_length=args.orderby_length,
                sortby_shuffle=args.shuffle,
                sortby_bpm=args.orderby_bpm,
                sortby_publisher=args.orderby_publisher,
                descending=args.descending,
            )
        # Write playlist to file
        playlist_name = str(
            args.playlist
            if args.playlist != "."
            else abspath(args.playlist).replace("/", " ").replace("\\", " ")
        )
        vprint(args.verbose, f"write playlist {playlist_name}")
        write_playlist(playlist_name, args.open_mode, playlist, args.max_tracks)
    else:
        print(
            f"warning: no multimedia files are found here: {','.join([abspath(dir) for dir in args.directories])}"
        )

    # Count files into playlist
    if args.count:
        vprint(args.verbose, f"count files into playlist {args.playlist}")
        print(len(playlist.files))


def main():
    """Main function of make playlist"""
    try:
        main_cli()
    except Exception as err:
        report_issue(err, tb=EXPLAIN_ERROR)


# endregion

# region main
if __name__ == "__main__":
    main()

# endregion
