import os
import shutil
from PIL import Image
import piexif
from datetime import datetime, timedelta
import json
from PIL.ExifTags import TAGS
import re

def dms_coordinate(coordinate, ref):
    degrees = int(coordinate)
    minutes = int((coordinate - degrees) * 60)
    seconds = int((coordinate - degrees - minutes / 60) * 3600 * 100)
    return [(degrees, 1), (minutes, 1), (seconds, 100)], ref

def parse_offset_time(offset_str):
    """Parse the offset time string and return a timedelta."""
    match = re.match(r"([+-])(\d{2}):(\d{2})", offset_str)
    if match:
        sign, hours, minutes = match.groups()
        offset = timedelta(hours=int(hours), minutes=int(minutes))
        return offset if sign == '+' else -offset
    return timedelta()

def update_location_tags(folder_path, location_history_file):
    with open(location_history_file, 'r') as file:
        location_data = json.load(file)

    for location in location_data['locations']:
        time_format = "%Y-%m-%dT%H:%M:%S.%fZ" if '.' in location['timestamp'] else "%Y-%m-%dT%H:%M:%SZ"
        location['datetime'] = datetime.strptime(location['timestamp'], time_format)

    noExifFolder = os.path.join(folder_path, 'noExif')
    if not os.path.exists(noExifFolder):
        os.makedirs(noExifFolder)

    taggedAlreadyFolder = os.path.join(folder_path, 'taggedAlready')
    if not os.path.exists(taggedAlreadyFolder):
        os.makedirs(taggedAlreadyFolder)

    taggedFolder = os.path.join(folder_path, 'tagged')
    if not os.path.exists(taggedFolder):
        os.makedirs(taggedFolder)

    noLocationFolder = os.path.join(folder_path, 'noLocation')
    if not os.path.exists(noLocationFolder):
        os.makedirs(noLocationFolder)

    def find_closest_location(image_datetime):
        closest_location = None
        last_time_diff = timedelta.max

        if image_datetime <= location_data['locations'][0]['datetime']:
            return None

        for location in location_data['locations']:
            time_diff = image_datetime - location['datetime']
            if time_diff <= timedelta(0):
                if abs(time_diff) < abs(last_time_diff):
                    closest_location = location
                break
            closest_location = location
            last_time_diff = time_diff

        return closest_location

    for filename in os.listdir(folder_path):
        if filename.lower().endswith('.jpg'):
            file_path = os.path.join(folder_path, filename)

            try:
                image = Image.open(file_path)

                print(f"Processing {filename}")

                if 'exif' in image.info:
                    exif_data = piexif.load(image.info['exif'])
                    timezone_offset = timedelta()

                    datetime_tag = None
                    if 'Exif' in exif_data:
                        if piexif.ExifIFD.DateTimeOriginal in exif_data['Exif']:
                            datetime_tag = exif_data['Exif'][piexif.ExifIFD.DateTimeOriginal].decode()
                        elif piexif.ImageIFD.DateTime in exif_data['0th']:
                            datetime_tag = exif_data['0th'][piexif.ImageIFD.DateTime].decode()

                        if datetime_tag:

                            gps_info = exif_data['GPS']
                            gps_longitude = gps_info.get(4)  # 4 is the tag for 'GPSLongitude' in GPSInfo
                            gps_longitude_ref = gps_info.get(3)  # 3 is the tag for 'GPSLongitudeRef'

                            if gps_longitude and gps_longitude_ref:
                                exif_bytes = image.getexif()
                                image.save(file_path, "jpeg", exif=exif_bytes)
                                shutil.move(file_path, os.path.join(taggedAlreadyFolder, filename))
                                print(f"Moved {filename} to {taggedAlreadyFolder}")
                            else:

                                image_datetime = datetime.strptime(datetime_tag, "%Y:%m:%d %H:%M:%S")

                                if 36881 in exif_data['Exif']:  # OffsetTime tag
                                    offset_str = exif_data['Exif'][36881].decode()
                                    timezone_offset = parse_offset_time(offset_str)
                                    image_datetime = image_datetime - timezone_offset

                                closest_location = find_closest_location(image_datetime)
                                if closest_location:

                                    noLocation = False

                                    # Convert latitude and longitude
                                    lat = closest_location['latitudeE7'] / 1e7
                                    lon = closest_location['longitudeE7'] / 1e7
                                    lat_ref = 'N' if lat >= 0 else 'S'
                                    lon_ref = 'E' if lon >= 0 else 'W'
                                    lat_dms, lat_ref = dms_coordinate(abs(lat), lat_ref)
                                    lon_dms, lon_ref = dms_coordinate(abs(lon), lon_ref)

                                    # Update EXIF data with GPS information
                                    exif_data['GPS'] = {
                                        piexif.GPSIFD.GPSLatitudeRef: lat_ref,
                                        piexif.GPSIFD.GPSLatitude: lat_dms,
                                        piexif.GPSIFD.GPSLongitudeRef: lon_ref,
                                        piexif.GPSIFD.GPSLongitude: lon_dms
                                    }

                                    # Access the thumbnail data
                                    thumbnail_data = exif_data.get('thumbnail')

                                    if thumbnail_data:
                                        thumbnail_size = len(thumbnail_data)

                                        # Check if the thumbnail size is greater than 64kB
                                        if thumbnail_size > 64000:
                                            print("The thumbnail is too large.")
                                            exif_data['thumbnail'] = None

                                    # Check and correct the 'ComponentsConfiguration' if necessary
                                    if 37121 in exif_data['Exif']:
                                        value = exif_data['Exif'][37121]
                                        if isinstance(value, tuple):
                                            # Convert the tuple to an appropriate format, e.g., bytes
                                            # This conversion depends on the expected format of this EXIF tag
                                            exif_data['Exif'][37121] = bytes(value)
                                    if 37510 in exif_data['Exif']:
                                        value = exif_data['Exif'][37510]
                                        if isinstance(value, tuple):
                                            # Convert the tuple to an appropriate format, e.g., bytes
                                            # This conversion depends on the expected format of this EXIF tag
                                            exif_data['Exif'][37510] = bytes(value)

                                    # Save updated EXIF data back to image
                                    exif_bytes = piexif.dump(exif_data)
                                    image.save(file_path, "jpeg", exif=exif_bytes)
                                    shutil.move(file_path, os.path.join(taggedFolder, filename))
                                    print(f"Updated location for {filename} to {lat}, {lon}")
                                    print(f"Moved {filename} to {taggedFolder}")
                                    
                                else:
                                    exif_bytes = image.getexif()
                                    image.save(file_path, "jpeg", exif=exif_bytes)
                                    shutil.move(file_path, os.path.join(noLocationFolder, filename))
                                    print(f"Moved {filename} to {noLocationFolder}")

            except Exception as e:
                print(f"Error processing {filename}: {e}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Geotag JPEG photos using a Google Takeout location history (Records.json)."
    )
    parser.add_argument("--images", default="images", help="folder containing the JPEGs to tag (default: images)")
    parser.add_argument("--records", default="Records.json", help="path to Records.json (default: Records.json)")
    args = parser.parse_args()

    update_location_tags(args.images, args.records)
