
import os

from backend.hashing import calculate_file_hash
from backend.duplicate_finder import find_duplicates
from backend.tree import NaryTree


EXCLUDED_FOLDERS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules"
}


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


def scan_directory(directory_path):
    """Scan files, detect duplicates, and build an N-ary Tree."""

    if not os.path.exists(directory_path):
        raise FileNotFoundError("The selected folder does not exist.")

    if not os.path.isdir(directory_path):
        raise NotADirectoryError("The selected path is not a folder.")

    root_path = os.path.normcase(os.path.realpath(directory_path))
    root_name = os.path.basename(root_path)

    files = []
    folders = []

    # Initialize the N-ary Tree
    file_tree = NaryTree(root_name, root_path)

    for current_path, directory_names, file_names in os.walk(root_path):

        directory_names[:] = [
            folder for folder in directory_names
            if folder not in EXCLUDED_FOLDERS
        ]

        # Collect folders
        for folder_name in directory_names:
            folder_path = os.path.normcase(
                os.path.realpath(
                    os.path.join(current_path, folder_name)
                )
            )

            folders.append({
                "name": folder_name,
                "path": folder_path
            })

        # Collect files and calculate hashes
        for file_name in file_names:
            file_path = os.path.normcase(
                os.path.realpath(
                    os.path.join(current_path, file_name)
                )
            )

            try:
                file_size = os.path.getsize(file_path)

                # Skip empty files
                if file_size == 0:
                    continue

                file_type = os.path.splitext(file_name)[1].lower()
                file_hash = calculate_file_hash(file_path)

                if file_hash is None:
                    continue

                files.append({
                    "name": file_name,
                    "path": file_path,
                    "size": file_size,
                    "type": file_type,
                    "hash": file_hash
                })

            except OSError:
                continue

    # Add folders to the tree, parents before children
    folders.sort(key=lambda folder: folder["path"].count(os.sep))

    for folder in folders:
        parent_path = os.path.dirname(folder["path"])

        file_tree.add_node(
            parent_path,
            folder["name"],
            folder["path"],
            is_file=False
        )

    # Add files to the tree
    for file_info in files:
        parent_path = os.path.dirname(file_info["path"])

        file_tree.add_node(
            parent_path,
            file_info["name"],
            file_info["path"],
            is_file=True
        )

    # Find duplicate files using their hashes
    duplicates = find_duplicates(files)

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
