import os
from collections import defaultdict

from backend.hashing import calculate_file_hash
from backend.duplicate_finder import find_duplicates
from backend.tree import NaryTree


EXCLUDED_FOLDERS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "appdata",
    "$recycle.bin",
    "system volume information",
    "windows",
    "program files",
    "program files (x86)",
    "programdata",
}


def should_skip_dir(dir_name: str) -> bool:
    low = dir_name.lower()
    return low in EXCLUDED_FOLDERS or (dir_name.startswith(".") and dir_name not in {".", ".."})


def serialize_tree(node):
    """Convert a TreeNode into a JSON-compatible dictionary."""
    return {
        "name": node.name,
        "path": node.path,
        "is_file": node.is_file,
        "children": [
            serialize_tree(child)
            for child in node.children
        ]
    }


def _walk_scandir(current_dir: str, folders: list, files: list):
    """Fast recursive directory walk using os.scandir."""
    try:
        with os.scandir(current_dir) as entries:
            for entry in entries:
                try:
                    name = entry.name
                    if entry.is_dir(follow_symlinks=False):
                        if should_skip_dir(name):
                            continue

                        folder_path = os.path.normcase(entry.path)
                        folders.append({
                            "name": name,
                            "path": folder_path,
                        })
                        _walk_scandir(entry.path, folders, files)

                    elif entry.is_file(follow_symlinks=False):
                        stat_info = entry.stat(follow_symlinks=False)
                        file_size = stat_info.st_size

                        # Skip empty files
                        if file_size == 0:
                            continue

                        file_path = os.path.normcase(entry.path)
                        file_type = os.path.splitext(name)[1].lower()

                        files.append({
                            "name": name,
                            "path": file_path,
                            "size": file_size,
                            "type": file_type,
                            "hash": None,
                        })
                except OSError:
                    continue
    except OSError:
        return


def scan_directory(directory_path):
    """Scan files, detect duplicates, and build an N-ary Tree."""
    if not os.path.exists(directory_path):
        raise FileNotFoundError("The selected folder does not exist.")

    if not os.path.isdir(directory_path):
        raise NotADirectoryError("The selected path is not a folder.")

    root_path = os.path.normcase(os.path.realpath(directory_path))
    root_name = os.path.basename(root_path) or root_path

    files = []
    folders = []

    # 1. Fast directory traversal with os.scandir
    _walk_scandir(root_path, folders, files)

    # 2. Only hash files that share the exact same byte size (huge speedup on large folders)
    size_groups = defaultdict(list)
    for file_info in files:
        size_groups[file_info["size"]].append(file_info)

    for same_size_files in size_groups.values():
        if len(same_size_files) < 2:
            continue
        for file_info in same_size_files:
            try:
                file_info["hash"] = calculate_file_hash(file_info["path"])
            except OSError:
                file_info["hash"] = None

    # 3. Build N-ary Tree (parents before children)
    file_tree = NaryTree(root_name, root_path)
    folders.sort(key=lambda folder: folder["path"].count(os.sep))

    for folder in folders:
        parent_path = os.path.dirname(folder["path"])
        file_tree.add_node(
            parent_path,
            folder["name"],
            folder["path"],
            is_file=False
        )

    for file_info in files:
        parent_path = os.path.dirname(file_info["path"])
        file_tree.add_node(
            parent_path,
            file_info["name"],
            file_info["path"],
            is_file=True
        )

    # 4. Find duplicate files among hashed candidates
    hashed_files = [f for f in files if f["hash"] is not None]
    duplicates = find_duplicates(hashed_files)

    return {
        "root": root_path,
        "folders": folders,
        "files": files,
        "duplicates": duplicates,
        "tree": serialize_tree(file_tree.root),
        "total_tree_nodes": file_tree.count_nodes(),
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
    print("Total tree nodes:", scan_results["total_tree_nodes"])

    print("\n===== N-ARY TREE =====")

    def display_node(node, level=0):
        prefix = "    " * level
        label = "FILE" if node["is_file"] else "FOLDER"

        print(f"{prefix}[{label}] {node['name']}")

        for child in node["children"]:
            display_node(child, level + 1)

    display_node(scan_results["tree"])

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