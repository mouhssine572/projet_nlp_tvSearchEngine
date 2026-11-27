import logging
import os
import sys

import archive_utils
import database_builder
import subtitle_cleaning

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import DB_PATH, SUBTITLES_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

# Step 1: Extract the zipped files
folder_path = SUBTITLES_DIR
bad_zip_files = archive_utils.unzip_all_folder(folder_path)

# Display the ZIP files that could not be decompressed
if bad_zip_files:
    logger.warning("The following files could not be decompressed: %s", ", ".join(bad_zip_files))
else:
    logger.info("All ZIP files were successfully decompressed.")

# Step 2: Group the subtitles into text files (this takes a lot of time)
subtitles_path = SUBTITLES_DIR
subtitle_cleaning.group_subtitles_by_series(subtitles_path)

# Step 3: Create the database
db_path = DB_PATH
database_builder.create_database(db_path)

# Step 4: Insert data from text files into the database
database_builder.insert_into_database(db_path, subtitles_path)
