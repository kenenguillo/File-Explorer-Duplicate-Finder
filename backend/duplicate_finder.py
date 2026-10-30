import os
from backend.hashing import calculate_file_hash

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
    
    # Walk through all directories and files in the given path
    for root, dirs, files in os.walk(directory_path):
        for filename in files:
            file_path = os.path.join(root, filename)
            
            # Calculate the hash for the current file
            file_hash = calculate_file_hash(file_path)
            
            if file_hash is None:
                continue # Skip files that couldn't be read
                
            # If the hash already exists, we found a duplicate!
            if file_hash in hashes_dict:
                hashes_dict[file_hash].append(file_path)
            else:
                hashes_dict[file_hash] = [file_path]
                
    # Filter the dictionary to keep ONLY hashes that have more than one file path (duplicates)
    duplicates = {h_val: paths for h_val, paths in hashes_dict.items() if len(paths) > 1}
    
    return duplicates

if __name__ == "__main__":
    # Quick test for duplicate finder
    test_dir = "."
    print(f"Scanning '{test_dir}' for duplicates...")
    dups = find_duplicates(test_dir)
    print(f"Scan complete. Found {len(dups)} sets of duplicate files.")