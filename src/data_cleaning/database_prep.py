import useful_functions_1
import useful_functions_2
import useful_functions_3

# Step 1: Extract the zipped files
folder_path = "./data/subtitles" 
bad_zip_files = useful_functions_2.unzip_all_folder(folder_path)

# Display the ZIP files that could not be decompressed
if bad_zip_files:
    print("\nThe following files could not be decompressed:")
    for bad_file in bad_zip_files:
        print(bad_file)
else:
    print("\nAll ZIP files were successfully decompressed.")

# Step 2: Group the subtitles into text files (this takes a lot of time)
subtitles_path = '../../data/subtitles'
useful_functions_1.group_subtitles_by_series(subtitles_path)

# Step 3: Create the database
db_path = '../../data/subtitleData.db'
useful_functions_3.create_database(db_path)

# Step 4: Insert data from text files into the database
useful_functions_3.insert_into_database(db_path, subtitles_path)