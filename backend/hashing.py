
import hashlib


def calculate_file_hash(file_path):
    """Calculate the SHA-256 hash of a file."""
    sha256 = hashlib.sha256()

    try:
        with open(file_path, "rb") as file:
            for chunk in iter(lambda: file.read(4096), b""):
                sha256.update(chunk)

        return sha256.hexdigest()

    except (OSError, PermissionError) as error:
        print(f"Error reading {file_path}: {error}")
        return None


def calculate_content_hash(content):
    """Calculate SHA-256 hash from bytes content."""
    return hashlib.sha256(content).hexdigest()

