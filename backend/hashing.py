import hashlib
import os


def calculate_partial_hash(file_path, chunk_size=65536):
    """
    Computes a fast hash from the start, middle, and end of a file
    to quickly filter out non-duplicate files of the same size.
    """
    blake = hashlib.blake2b(digest_size=16)

    try:
        file_size = os.path.getsize(file_path)
        with open(file_path, "rb") as f:
            blake.update(f.read(chunk_size))

            if file_size > chunk_size * 2:
                f.seek(file_size // 2)
                blake.update(f.read(chunk_size))

                f.seek(max(0, file_size - chunk_size))
                blake.update(f.read(chunk_size))

        return blake.hexdigest()

    except FileNotFoundError:
        print(f"Error: File not found at '{file_path}'.")
        return None
    except PermissionError:
        print(f"Error: Permission denied to access '{file_path}'.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred while partial-hashing '{file_path}': {e}")
        return None


def calculate_file_hash(file_path, chunk_size=1024 * 1024):
    """
    Computes the full SHA-256 hash of a file efficiently by reading
    it in larger binary chunks (default 1 MB).
    """
    sha256_hash = hashlib.sha256()

    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()

    except FileNotFoundError:
        print(f"Error: File not found at '{file_path}'.")
        return None
    except PermissionError:
        print(f"Error: Permission denied to access '{file_path}'.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred while hashing '{file_path}': {e}")
        return None