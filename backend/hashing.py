import hashlib

def calculate_file_hash(file_path, chunk_size=8192):
    """
    Computes the SHA-256 hash of a file efficiently by reading it in binary chunks.
    
    Parameters:
    - file_path (str): The path to the file to be hashed.
    - chunk_size (int): The size of chunks to read into memory (default 8KB).
    
    Returns:
    - str: The 64-character hexadecimal SHA-256 hash string, or None if an error occurs.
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
