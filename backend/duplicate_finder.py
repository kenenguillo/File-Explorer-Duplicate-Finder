from collections import defaultdict


def find_duplicates(files):
    """
    Find duplicate files using file size and SHA-256 hashes.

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
    if not files:
        return []

    # Step 1: Group by file size first (files with unique sizes cannot be duplicates)
    size_groups = defaultdict(list)
    for file_info in files:
        if file_info.get("hash") is not None:
            size_groups[file_info.get("size")].append(file_info)

    # Step 2: Only group by SHA-256 within same-sized file groups
    hash_groups = defaultdict(list)
    for grouped_by_size in size_groups.values():
        if len(grouped_by_size) < 2:
            continue
        for file_info in grouped_by_size:
            hash_groups[file_info["hash"]].append(file_info)

    # Step 3: Build duplicate groups and optionally sort largest/most copies first
    duplicates = [
        {
            "hash": file_hash,
            "files": grouped_files,
            "count": len(grouped_files),
            "size": grouped_files[0].get("size", 0),
        }
        for file_hash, grouped_files in hash_groups.items()
        if len(grouped_files) > 1
    ]

    duplicates.sort(key=lambda g: g["size"] * (g["count"] - 1), reverse=True)
    return duplicates


def display_duplicates(duplicates):
    """Display duplicate groups in the terminal."""
    if not duplicates:
        print("No duplicate files found.")
        return

    print("\n===== DUPLICATE FILES =====")

    for group_number, group in enumerate(duplicates, start=1):
        files_in_group = group["files"]
        print(f"\nDuplicate Group {group_number}")
        print("SHA-256:", group["hash"])
        print("Copies:", group["count"])

        for file_info in files_in_group:
            print("-", file_info["path"])