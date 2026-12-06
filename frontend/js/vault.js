let currentPin = "";
let isVaultResetMode = false;

function resetVaultModalState() {
    isVaultResetMode = false;

    const pinInput = document.getElementById("vault-pin-input");
    const pinError = document.getElementById("pin-error");
    const resetFields = document.getElementById("vault-reset-fields");
    const accountPasswordInput = document.getElementById("vault-account-password");
    const toggleBtn = document.getElementById("vault-reset-toggle-btn");
    const pinSection = document.getElementById("pin-section");
    const promptText = pinSection ? pinSection.querySelector("p") : null;
    const actionButton = pinSection
        ? (pinSection.querySelector("button[type='submit']") || pinSection.querySelector("button"))
        : null;

    if (pinInput) pinInput.value = "";
    if (pinError) pinError.innerText = "";
    if (accountPasswordInput) accountPasswordInput.value = "";
    if (resetFields) resetFields.style.display = "none";
    if (promptText) promptText.innerText = "Enter your 4-digit PIN to unlock:";
    if (actionButton) actionButton.innerText = "Unlock";
    if (toggleBtn) toggleBtn.innerText = "Forgot PIN? Reset it";
}

function openVaultModal() {
    currentPin = "";
    resetVaultModalState();

    const pinSection = document.getElementById("pin-section");
    const vaultContent = document.getElementById("vault-content");
    if (pinSection) pinSection.style.display = "block";
    if (vaultContent) vaultContent.style.display = "none";

    document.getElementById("vault-modal").style.display = "flex";
}

function closeVaultModal() {
    document.getElementById("vault-modal").style.display = "none";
    currentPin = "";
    resetVaultModalState();
}

function toggleVaultResetMode() {
    isVaultResetMode = !isVaultResetMode;

    const pinInput = document.getElementById("vault-pin-input");
    const pinError = document.getElementById("pin-error");
    const resetFields = document.getElementById("vault-reset-fields");
    const accountPasswordInput = document.getElementById("vault-account-password");
    const toggleBtn = document.getElementById("vault-reset-toggle-btn");
    const pinSection = document.getElementById("pin-section");
    const promptText = pinSection ? pinSection.querySelector("p") : null;
    const actionButton = pinSection
        ? (pinSection.querySelector("button[type='submit']") || pinSection.querySelector("button"))
        : null;

    if (pinError) pinError.innerText = "";
    if (pinInput) pinInput.value = "";
    if (accountPasswordInput) accountPasswordInput.value = "";

    if (isVaultResetMode) {
        if (resetFields) resetFields.style.display = "block";
        if (promptText) promptText.innerText = "Enter a new PIN (4+ chars) and your account password:";
        if (actionButton) actionButton.innerText = "Reset PIN";
        if (toggleBtn) toggleBtn.innerText = "Cancel reset";
    } else {
        if (resetFields) resetFields.style.display = "none";
        if (promptText) promptText.innerText = "Enter your 4-digit PIN to unlock:";
        if (actionButton) actionButton.innerText = "Unlock";
        if (toggleBtn) toggleBtn.innerText = "Forgot PIN? Reset it";
    }
}

function renderVaultFiles(files = []) {
    const listEl = document.getElementById("vault-file-list");
    if (!listEl) return;

    listEl.innerHTML = "";
    files.forEach(file => {
        const li = document.createElement("li");
        li.innerText = typeof file === "string" ? file : (file.name || file.filename || "");
        listEl.appendChild(li);
    });
}

async function resetVaultPin(newPin) {
    const errorMsg = document.getElementById("pin-error");
    const accountPasswordInput = document.getElementById("vault-account-password");
    const accountPassword = accountPasswordInput ? accountPasswordInput.value : "";

    if (!newPin || newPin.trim().length < 4) {
        errorMsg.innerText = "New PIN must be at least 4 characters.";
        return;
    }

    if (!accountPassword) {
        errorMsg.innerText = "Please enter your account password to reset the PIN.";
        return;
    }

    try {
        const response = await fetch("/api/vault/reset-pin", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({
                new_pin: newPin.trim(),
                account_password: accountPassword
            })
        });

        const data = await response.json();

        if (response.ok && data.success !== false) {
            currentPin = newPin.trim();
            resetVaultModalState();
            document.getElementById("pin-section").style.display = "none";
            document.getElementById("vault-content").style.display = "block";
            await verifyVaultPin(currentPin);
        } else {
            errorMsg.innerText = data.error || data.message || "Could not reset Vault PIN.";
        }
    } catch (err) {
        errorMsg.innerText = "Failed to connect to vault backend.";
    }
}

async function verifyVaultPin(overridePin = null) {
    const pinInput = document.getElementById("vault-pin-input");
    const pin = typeof overridePin === "string"
        ? overridePin
        : (pinInput ? pinInput.value : "");
    const errorMsg = document.getElementById("pin-error");

    if (isVaultResetMode && typeof overridePin !== "string") {
        await resetVaultPin(pin);
        return;
    }

    try {
        const response = await fetch("/api/vault/files", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ pin: pin })
        });

        const data = await response.json();

        if (response.ok) {
            currentPin = pin;
            errorMsg.innerText = "";
            document.getElementById("pin-section").style.display = "none";
            document.getElementById("vault-content").style.display = "block";
            renderVaultFiles(data.files || []);
        } else {
            errorMsg.innerText = data.error || "Incorrect PIN.";
        }
    } catch (err) {
        errorMsg.innerText = "Failed to connect to vault backend.";
    }
}

async function uploadToVault() {
    const fileInput = document.getElementById("vault-file-input");
    if (fileInput.files.length === 0) {
        alert("Please select a file first.");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    formData.append("pin", currentPin);

    const response = await fetch("/api/vault/upload", {
        method: "POST",
        credentials: "include",
        body: formData
    });

    const result = await response.json();
    if (response.ok) {
        alert(result.message);
        verifyVaultPin(currentPin);
        fileInput.value = "";
    } else {
        alert(result.error || "Upload failed.");
    }
}