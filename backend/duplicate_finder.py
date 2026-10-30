import os
try:
    from backend.hashing import calculate_file_hash
except ModuleNotFoundError:
    from hashing import calculate_file_hash


def find_duplicates(directory_path):
    """
    Scans a directory recursively to find duplicate files based on their SHA-256 hashes.
    
    Parameters:
    - directory_path (str): The path of the folder to scan.
    
    Returns:
    - dict: A dictionary where keys are SHA-256 hashes and values are lists of file paths 
            that share that hash (only includes files that actually have duplicates).
    """
    hashes_dict = {}
    
    for root, dirs, files in os.walk(directory_path):
        for filename in files:
            file_path = os.path.join(root, filename)
            
            file_hash = calculate_file_hash(file_path)
            
            if file_hash is None:
                continue
                
            if file_hash in hashes_dict:
                hashes_dict[file_hash].append(file_path)
            else:
                hashes_dict[file_hash] = [file_path]
                
    duplicates = {h_val: paths for h_val, paths in hashes_dict.items() if len(paths) > 1}
    
    return duplicates
