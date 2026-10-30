
from collections import defaultdict
from backend.hashing import calculate_file_hash


def find_duplicates(files):
    """
    Find duplicate files using their SHA-256 hashes.

    Expected input:
    [
        {"name": "file1.txt", "path": "folder/file1.txt"},
        {"name": "file2.txt", "path": "folder/file2.txt"}
    ]
    """

    hash_groups = defaultdict(list)

    for file_info in files:
        file_path = file_info["path"]

        file_hash = calculate_file_hash(file_path)

        if file_hash is not None:
            hash_groups[file_hash].append(file_info)

    duplicates = []

    for file_hash, grouped_files in hash_groups.items():
        if len(grouped_files) > 1:
            duplicates.append({
                "hash": file_hash,
                "files": grouped_files,
                "count": len(grouped_files)
            })

    return duplicates


def display_duplicates(duplicates):
    """Display duplicate files in the terminal."""

    if not duplicates:
        print("No duplicate files found.")
        return

    print("\n===== DUPLICATE FILES =====")

    for group_number, group in enumerate(duplicates, start=1):
        print(f"\nGroup {group_number}")
        print(f"SHA-256: {group['hash']}")
        print(f"Copies: {group['count']}")

        for file_info in group["files"]:
            print(f" - {file_info['path']}")
