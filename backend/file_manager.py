
import os
from backend.hashing import calculate_file_hash
from backend.duplicate_finder import find_duplicates

EXCLUDED_FOLDERS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules"
}

def scan_directory(directory_path):
    if not os.path.exists(directory_path):
        raise FileNotFoundError("The selected folder does not exist.")

    if not os.path.isdir(directory_path):
        raise NotADirectoryError("The selected path is not a folder.")

    files = []
    folders = []

    for current_path, directory_names, file_names in os.walk(directory_path):

        # Exclude unnecessary folders
        directory_names[:] = [
            folder for folder in directory_names
            if folder not in EXCLUDED_FOLDERS
        ]

        for folder_name in directory_names:
            folder_path = os.path.join(current_path, folder_name)

            folders.append({
                "name": folder_name,
                "path": folder_path
            })

        for file_name in file_names:
            file_path = os.path.join(current_path, file_name)

            try:
                file_size = os.path.getsize(file_path)
                file_type = os.path.splitext(file_name)[1].lower()
                file_hash = calculate_file_hash(file_path)

                files.append({
                    "name": file_name,
                    "path": file_path,
                    "size": file_size,
                    "type": file_type,
                    "hash": file_hash
                })

            except OSError:
                continue

    duplicates = find_duplicates(files)

    return {
        "root": os.path.abspath(directory_path),
        "folders": folders,
        "files": files,
        "duplicates": duplicates,
        "total_folders": len(folders),
        "total_files": len(files),
        "total_duplicate_groups": len(duplicates)
    }


def display_scan_results(scan_results):
    print("\n===== FILE SCAN RESULTS =====")
    print("Root folder:", scan_results["root"])
    print("Total folders:", scan_results["total_folders"])
    print("Total files:", scan_results["total_files"])
    print("Duplicate groups:", scan_results["total_duplicate_groups"])

    print("\n===== DUPLICATE FILES =====")

    if not scan_results["duplicates"]:
        print("No duplicate files found.")
        return

    for group_number, group in enumerate(
        scan_results["duplicates"], start=1
    ):
        print(f"\nDuplicate Group {group_number}")
        print("Copies:", group["count"])

        for file in group["files"]:
            print("-", file["path"])
