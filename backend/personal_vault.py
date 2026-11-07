import os
import hashlib
from werkzeug.utils import secure_filename

class PersonalVault:
    def __init__(self, vault_dir="secure_vault", pin_hash=None):
        self.vault_dir = vault_dir
        # Default fallback PIN hash (change this or set via database later)
        self.pin_hash = pin_hash or hashlib.sha256("1234".encode()).hexdigest()
        if not os.path.exists(self.vault_dir):
            os.makedirs(self.vault_dir)

    def verify_pin(self, entered_pin):
        """Verify the user's entered PIN against the stored hash."""
        entered_hash = hashlib.sha256(entered_pin.encode()).hexdigest()
        return entered_hash == self.pin_hash

    def store_file(self, file_storage, entered_pin):
        """Save a file into the vault only if the PIN is correct."""
        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")
        
        filename = secure_filename(file_storage.filename)
        destination = os.path.join(self.vault_dir, filename)
        file_storage.save(destination)
        return {"status": "success", "message": f"File {filename} secured in Personal Vault."}

    def list_vault_files(self, entered_pin):
        """List files in the vault if the PIN is correct."""
        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")
        
        return os.listdir(self.vault_dir)