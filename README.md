# geotagger

Geotag your photos using your Google Location History.

Many photos — from older cameras, or phones with GPS disabled — have no location
information in their EXIF data. If you used Google Location History (Timeline),
Google knows where you were when the photo was taken. This tool matches each
photo's timestamp against your exported location history and writes the closest
recorded GPS coordinates into the photo's EXIF data.

## Getting your location history

The scripts expect the `Records.json` file from a Google Takeout export of your
Location History:

1. Go to [Google Takeout](https://takeout.google.com/).
2. Select only **Location History (Timeline)** and export.
3. Extract the archive and find `Records.json`.

> **Note:** In 2024 Google moved Timeline data on-device. If your export does
> not contain a `Records.json` with `latitudeE7`/`longitudeE7` entries (the
> "Records" format), it will not work with these scripts. On Android you can
> still export a compatible history via Settings → Location → Location Services
> → Timeline, though the newer semantic format may need conversion first.

## Installation

Requires Python 3.8+.

```bash
pip install -r requirements.txt
```

## Usage

### Geotag photos: `geotagger.py`

Put the JPEGs you want to tag into a folder (default: `images/`) next to your
`Records.json`, then run:

```bash
python geotagger.py [--images images] [--records Records.json]
```

For every photo, the script reads the EXIF capture time (honoring the timezone
offset tag if present), finds the closest location record, and writes it as GPS
EXIF data. Photos are sorted into subfolders by result:

| Folder | Meaning |
| --- | --- |
| `tagged/` | GPS coordinates were written successfully |
| `taggedAlready/` | The photo already had GPS EXIF data (left untouched) |
| `noLocation/` | No matching location record was found for the capture time |
| `noExif/` | The photo has no usable EXIF timestamp |

### Helper scripts

**`separateUntagged.py`** — split a folder into photos with and without GPS
EXIF data, e.g. to find out which photos need geotagging in the first place:

```bash
python separateUntagged.py [--source images] [--destination tagged]
```

**`addoriginalTimeInfo.py`** — for photos with no EXIF timestamp but a
timestamp in the filename (`YYYYMMDD_HHMMSS.jpg`, the common Android camera
naming): writes the filename timestamp into the EXIF date fields. Operates on
all JPEGs in the current directory.

```bash
python addoriginalTimeInfo.py
```

**`renameFromOriginalTimeInfo.py`** — the reverse: renames photos in an
`images/` subdirectory to `YYYYMMDD_HHMMSS.jpg` based on their EXIF timestamp,
detecting duplicates (same name and file size) along the way. Results go into
`renamed/`, `duplicates/`, and `invalid/`.

```bash
python renameFromOriginalTimeInfo.py
```

## Caveats

- **Work on copies.** The scripts modify and move your image files in place —
  keep a backup of your originals.
- Only JPEG files are supported for tagging (EXIF writing uses `piexif`).
- Timestamps without a timezone offset tag are assumed to be UTC; location
  matching may be off by your timezone for cameras that store local time
  without an offset.
- Your `Records.json` contains your complete movement history. Keep it out of
  the repository (the included `.gitignore` already excludes it) and delete it
  when you're done.

## License

[MIT](LICENSE)
