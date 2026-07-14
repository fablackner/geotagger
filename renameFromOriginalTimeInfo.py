import os
from PIL import Image
import piexif
from datetime import datetime

def is_valid_datetime(datetime_str):
    """Check if the datetime string is valid and not all zeros."""
    return datetime_str and datetime_str != '0000:00:00 00:00:00'

def extract_datetime(image):
    """Extract datetime from image metadata, prioritizing original datetime."""
    if 'exif' in image.info:
        try:
            exif_data = piexif.load(image.info['exif'])
        except Exception as e:
            print(f"Error loading EXIF data: {e}")
            return None
        
        datetime_tag = None

        if 'Exif' in exif_data and piexif.ExifIFD.DateTimeOriginal in exif_data['Exif']:
            potential_datetime = exif_data['Exif'][piexif.ExifIFD.DateTimeOriginal].decode()
            if is_valid_datetime(potential_datetime):
                datetime_tag = potential_datetime

        if not datetime_tag and '0th' in exif_data and piexif.ImageIFD.DateTime in exif_data['0th']:
            potential_datetime = exif_data['0th'][piexif.ImageIFD.DateTime].decode()
            if is_valid_datetime(potential_datetime):
                datetime_tag = potential_datetime

        if datetime_tag:
            try:
                return datetime.strptime(datetime_tag, "%Y:%m:%d %H:%M:%S")
            except ValueError:
                return None
    return None

def create_directories(base_dir):
    """Create directories for renamed, duplicates, and invalid files."""
    renamed_dir = os.path.join(base_dir, "renamed")
    duplicates_dir = os.path.join(base_dir, "duplicates")
    invalid_dir = os.path.join(base_dir, "invalid")
    
    os.makedirs(renamed_dir, exist_ok=True)
    os.makedirs(duplicates_dir, exist_ok=True)
    os.makedirs(invalid_dir, exist_ok=True)
    
    return renamed_dir, duplicates_dir, invalid_dir
def move_file(file_path, destination_path, reason):
    """Move file to the specified destination directory."""
    os.rename(file_path, destination_path)
    print(f"Moved: {file_path} -> {destination_path} ({reason})")

def rename_file_with_timestamp(file_path, renamed_dir, duplicates_dir, invalid_dir):
    """Rename file using extracted datetime, avoiding duplicates (including size), and move to appropriate directory."""
    try:
        image = Image.open(file_path)
        datetime_obj = extract_datetime(image)

        if datetime_obj:
            new_filename_base = datetime_obj.strftime("%Y%m%d_%H%M%S") + os.path.splitext(file_path)[1]
            new_file_path = os.path.join(renamed_dir, new_filename_base)
            counter = 1

            # Check for existing file, including size comparison
            while os.path.exists(new_file_path):
                if os.path.getsize(file_path) == os.path.getsize(new_file_path):
                    move_file(file_path, os.path.join(duplicates_dir, os.path.basename(file_path)), "duplicate (same filename and size)")
                    return  # Exit function after moving to duplicates
                else:
                    new_filename = f"{new_filename_base[:-4]}_{counter}{new_filename_base[-4:]}"
                    new_file_path = os.path.join(renamed_dir, new_filename)
                    counter += 1

            move_file(file_path, new_file_path, "file renamed")
        else:
            move_file(file_path, os.path.join(invalid_dir, os.path.basename(file_path)), "missing or invalid datetime")
    except (OSError, IOError) as e:
        print(f"Error processing {file_path}: {e}")

def process_images_in_directory(directory):
    """Process all images in the given 'images' subdirectory."""
    image_dir = os.path.join(directory, "images")
    if os.path.isdir(image_dir):
        renamed_dir, duplicates_dir, invalid_dir = create_directories(directory)
        
        for filename in os.listdir(image_dir):
            if filename.lower().endswith(('.jpg', '.jpeg')):
                file_path = os.path.join(image_dir, filename)
                rename_file_with_timestamp(file_path, renamed_dir, duplicates_dir, invalid_dir)
    else:
        print(f"Error: 'images' subdirectory not found in {directory}")

if __name__ == "__main__":
    current_directory = os.getcwd()
    process_images_in_directory(current_directory)
