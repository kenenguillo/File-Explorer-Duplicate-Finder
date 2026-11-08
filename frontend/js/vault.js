let currentPin = "";

function openVaultModal() {
    document.getElementById('vault-modal').style.display = 'flex';
}

function closeVaultModal() {
    document.getElementById('vault-modal').style.display = 'none';
    document.getElementById('vault-pin-input').value = "";
    document.getElementById('pin-error').innerText = "";
}

async function verifyVaultPin() {
    const pin = document.getElementById('vault-pin-input').value;
    const errorMsg = document.getElementById('pin-error');
    
    try {
        const response = await fetch('/api/vault/files', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ pin: pin })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentPin = pin; 
            errorMsg.innerText = "";
            document.getElementById('pin-section').style.display = 'none';
            document.getElementById('vault-content').style.display = 'block';
            
            const listEl = document.getElementById('vault-file-list');
            listEl.innerHTML = "";
            data.files.forEach(file => {
                const li = document.createElement('li');
                li.innerText = file;
                listEl.appendChild(li);
            });
        } else {
            errorMsg.innerText = data.error || "Incorrect PIN.";
        }
    } catch (err) {
        errorMsg.innerText = "Failed to connect to vault backend.";
    }
}

async function uploadToVault() {
    const fileInput = document.getElementById('vault-file-input');
    if (fileInput.files.length === 0) {
        alert("Please select a file first.");
        return;
    }

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('pin', currentPin);

    const response = await fetch('/api/vault/upload', {
        method: 'POST',
        body: formData
    });

    const result = await response.json();
    if (response.ok) {
        alert(result.message);
        verifyVaultPin(); 
        fileInput.value = "";
    } else {
        alert(result.error || "Upload failed.");
    }
}