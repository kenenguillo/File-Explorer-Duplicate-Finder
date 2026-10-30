
import os


def scan_directory(directory_path):
    """
    Scans a directory and collects information
    about all files and folders inside it.
    """

    if not os.path.exists(directory_path):
        raise FileNotFoundError("The selected folder does not exist.")

    if not os.path.isdir(directory_path):
        raise NotADirectoryError("The selected path is not a folder.")

    files = []
    folders = []

    for current_path, directory_names, file_names in os.walk(directory_path):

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

                files.append({
                    "name": file_name,
                    "path": file_path,
                    "size": file_size,
                    "type": file_type
                })

            except OSError:
                # Skip files that cannot be accessed.
                continue

    return {
        "root": os.path.abspath(directory_path),
        "folders": folders,
        "files": files,
        "total_folders": len(folders),
        "total_files": len(files)
    }


def display_scan_results(scan_results):
    """Displays a summary of the directory scan."""

    print("\n===== FILE SCAN RESULTS =====")
    print("Root folder:", scan_results["root"])
    print("Total folders:", scan_results["total_folders"])
    print("Total files:", scan_results["total_files"])

    print("\n===== FILES =====")

    for file in scan_results["files"]:
        print("Name:", file["name"])
        print("Path:", file["path"])
        print("Size:", file["size"], "bytes")
        print("Type:", file["type"])
        print("----------------------------")
