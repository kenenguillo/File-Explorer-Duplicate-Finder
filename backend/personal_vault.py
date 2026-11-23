import hashlib
import json
import os
from werkzeug.utils import secure_filename


class PersonalVault:
    def __init__(self, vault_dir="secure_vault", pin_hash=None):
        self.vault_dir = vault_dir
        os.makedirs(self.vault_dir, exist_ok=True)
        self._pin_file = os.path.join(self.vault_dir, "vault_pin.json")

        if pin_hash:
            self.pin_hash = pin_hash
            self._save_pin_hash()
        else:
            self.pin_hash = self._load_pin_hash()

    @staticmethod
    def _hash_pin(pin: str) -> str:
        return hashlib.sha256(str(pin).strip().encode()).hexdigest()

    def _load_pin_hash(self):
        if os.path.exists(self._pin_file):
            try:
                with open(self._pin_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("pin_hash"):
                        return data["pin_hash"]
            except (OSError, json.JSONDecodeError):
                pass
        return None

    def _save_pin_hash(self):
        with open(self._pin_file, "w", encoding="utf-8") as f:
            json.dump({"pin_hash": self.pin_hash}, f)

    def has_pin(self) -> bool:
        """Return True if a custom vault PIN has already been set."""
        return bool(self.pin_hash)

    def set_pin(self, new_pin: str):
        """Set a new PIN when no PIN is configured yet."""
        cleaned = str(new_pin).strip()
        if len(cleaned) < 4:
            raise ValueError("Vault PIN must be at least 4 characters.")
        if self.pin_hash:
            raise PermissionError("A Vault PIN is already set. Use change_pin instead.")

        self.pin_hash = self._hash_pin(cleaned)
        self._save_pin_hash()
        return {"status": "success", "message": "Vault PIN set successfully."}

    def change_pin(self, current_pin: str, new_pin: str):
        """Change an existing PIN after verifying the current PIN."""
        cleaned_new = str(new_pin).strip()
        if len(cleaned_new) < 4:
            raise ValueError("New Vault PIN must be at least 4 characters.")
        if not self.verify_pin(current_pin):
            raise PermissionError("Current Vault PIN is incorrect.")

        self.pin_hash = self._hash_pin(cleaned_new)
        self._save_pin_hash()
        return {"status": "success", "message": "Vault PIN updated successfully."}

    def verify_pin(self, entered_pin: str) -> bool:
        """Verify the user's entered PIN against the stored hash."""
        if not self.pin_hash or entered_pin is None:
            return False
        return self._hash_pin(entered_pin) == self.pin_hash

    def store_file(self, file_storage, entered_pin: str):
        """Save a file into the vault only if the PIN is correct."""
        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")

        filename = secure_filename(file_storage.filename)
        if not filename:
            raise ValueError("Invalid filename.")

        destination = os.path.join(self.vault_dir, filename)
        file_storage.save(destination)
        return {
            "status": "success",
            "message": f"File {filename} secured in Personal Vault.",
        }

    def list_vault_files(self, entered_pin: str):
        """List files in the vault if the PIN is correct."""
        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")

        return [
            name
            for name in os.listdir(self.vault_dir)
            if name != "vault_pin.json"
            and os.path.isfile(os.path.join(self.vault_dir, name))
        ]