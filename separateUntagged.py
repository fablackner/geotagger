import os
import shutil
from PIL import Image
from PIL.ExifTags import TAGS

def get_gps_info(image):
    """ Extract GPS info from the image's EXIF data """
    try:
        exif_data = image._getexif()
        if not exif_data:
            return None

        for tag, value in exif_data.items():
            decoded = TAGS.get(tag, tag)
            if decoded == 'GPSInfo':
                return value
    except:
        return None

def separate_images_with_gps(source_folder, destination_folder):
    """ Move images with GPS tags to a new folder """
    if not os.path.exists(destination_folder):
        os.makedirs(destination_folder)

    for filename in os.listdir(source_folder):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            file_path = os.path.join(source_folder, filename)
            try:
                with Image.open(file_path) as img:
                    if get_gps_info(img):
                        shutil.move(file_path, os.path.join(destination_folder, filename))
            except IOError:
                print(f"Error processing file: {filename}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Move images that already have GPS EXIF data into a separate folder."
    )
    parser.add_argument("--source", default="images", help="folder to scan (default: images)")
    parser.add_argument("--destination", default="tagged", help="folder for images with GPS data (default: tagged)")
    args = parser.parse_args()

    separate_images_with_gps(args.source, args.destination)
