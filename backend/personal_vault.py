
import hashlib
import json
import os
from werkzeug.utils import secure_filename


class PersonalVault:
    def __init__(self, vault_dir="secure_vault", pin_hash=None):
        self.vault_dir = os.path.abspath(vault_dir)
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
        return bool(self.pin_hash)

    def set_pin(self, new_pin: str):
        cleaned = str(new_pin).strip()

        if len(cleaned) < 4:
            raise ValueError("Vault PIN must be at least 4 characters.")

        if self.pin_hash:
            raise PermissionError("A Vault PIN is already set.")

        self.pin_hash = self._hash_pin(cleaned)
        self._save_pin_hash()

        return {
            "status": "success",
            "message": "Vault PIN set successfully."
        }

    def change_pin(self, current_pin: str, new_pin: str):
        cleaned_new = str(new_pin).strip()

        if len(cleaned_new) < 4:
            raise ValueError("New Vault PIN must be at least 4 characters.")

        if not self.verify_pin(current_pin):
            raise PermissionError("Current Vault PIN is incorrect.")

        self.pin_hash = self._hash_pin(cleaned_new)
        self._save_pin_hash()

        return {
            "status": "success",
            "message": "Vault PIN updated successfully."
        }

    def reset_pin(self, new_pin: str):
        cleaned = str(new_pin).strip()

        if len(cleaned) < 4:
            raise ValueError("New PIN must be at least 4 characters.")

        self.pin_hash = self._hash_pin(cleaned)
        self._save_pin_hash()

        return {
            "status": "success",
            "message": "Vault PIN has been reset. Your saved files are intact."
        }

    def verify_pin(self, entered_pin: str) -> bool:
        if not self.pin_hash or entered_pin is None:
            return False

        return self._hash_pin(entered_pin) == self.pin_hash

    def store_file(self, file_storage, entered_pin: str):
        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")

        filename = secure_filename(file_storage.filename)

        if not filename:
            raise ValueError("Invalid filename.")

        destination = os.path.join(self.vault_dir, filename)
        file_storage.save(destination)

        return {
            "status": "success",
            "message": f"File {filename} secured in Personal Vault."
        }

    def list_vault_files(self, entered_pin: str):
        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")

        return [
            name
            for name in os.listdir(self.vault_dir)
            if name != "vault_pin.json"
            and os.path.isfile(os.path.join(self.vault_dir, name))
            and not os.path.islink(os.path.join(self.vault_dir, name))
        ]

    def get_file_path(self, filename: str, entered_pin: str):
        """Return a secured file path after verifying the PIN."""

        if not self.verify_pin(entered_pin):
            raise PermissionError("Incorrect Vault PIN.")

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Invalid filename.")

        filename = filename.strip()
        safe_filename = secure_filename(filename)

        if (
            not safe_filename
            or safe_filename != filename
            or filename in {".", "..", "vault_pin.json"}
        ):
            raise ValueError("Invalid vault filename.")

        vault_root = os.path.realpath(self.vault_dir)
        target_path = os.path.join(vault_root, filename)

        if os.path.islink(target_path) or not os.path.isfile(target_path):
            raise FileNotFoundError("The selected file was not found.")

        if os.path.commonpath([vault_root, os.path.realpath(target_path)]) != vault_root:
            raise ValueError("Invalid vault file path.")

        return target_path

    def delete_file(self, filename: str, entered_pin: str):
        target_path = self.get_file_path(filename, entered_pin)

        os.remove(target_path)

        return {
            "status": "success",
            "message": f"{filename} was deleted from Personal Vault."
        }
