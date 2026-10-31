
from collections import defaultdict


def find_duplicates(files):
    """
    Find duplicate files using their SHA-256 hashes.

    Expected input:
    [
        {
            "name": "file1.txt",
            "path": "folder/file1.txt",
            "size": 100,
            "type": ".txt",
            "hash": "sha256_hash"
        }
    ]

    Returns a list of duplicate groups.
    """

    hash_groups = defaultdict(list)

    for file_info in files:
        file_hash = file_info.get("hash")

        if file_hash is None:
            continue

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
    """Display duplicate groups in the terminal."""

    if not duplicates:
        print("No duplicate files found.")
        return

    print("\n===== DUPLICATE FILES =====")

    for group_number, group in enumerate(duplicates, start=1):
        print(f"\nDuplicate Group {group_number}")
        print("SHA-256:", group["hash"])
        print("Copies:", group["count"])

        for file_info in group["files"]:
            print("-", file_info["path"])
