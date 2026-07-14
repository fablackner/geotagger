import os
from PIL import Image
import piexif
from datetime import datetime

def format_timestamp(filename):
    # Extracting the date and time from the filename (format: 'YYYYMMDD_HHMMSS')
    date_str, time_str = filename.split('_')
    year, month, day = date_str[:4], date_str[4:6], date_str[6:8]
    hour, minute, second = time_str[:2], time_str[2:4], time_str[4:6]

    # Formatting to EXIF date/time format: 'YYYY:MM:DD HH:MM:SS'
    return f"{year}:{month}:{day} {hour}:{minute}:{second}"

def update_image_timestamp(file_path):
    image = Image.open(file_path)
    exif_dict = piexif.load(image.info['exif'])

    # Format the new timestamp
    new_timestamp = format_timestamp(os.path.splitext(os.path.basename(file_path))[0])

    # Update the EXIF data
    exif_dict['0th'][piexif.ImageIFD.DateTime] = new_timestamp
    exif_dict['Exif'][piexif.ExifIFD.DateTimeOriginal] = new_timestamp
    exif_dict['Exif'][piexif.ExifIFD.DateTimeDigitized] = new_timestamp

    # Dump and save the new EXIF data
    exif_bytes = piexif.dump(exif_dict)
    image.save(file_path, "jpeg", exif=exif_bytes)

def update_images_in_current_directory():
    current_directory = os.getcwd()
    for filename in os.listdir(current_directory):
        if filename.lower().endswith(('.jpg', '.jpeg')):
            file_path = os.path.join(current_directory, filename)
            try:
                update_image_timestamp(file_path)
                print(f"Updated EXIF timestamp for {filename}")
            except Exception as e:
                print(f"Failed to update {filename}: {e}")

if __name__ == "__main__":
    update_images_in_current_directory()
