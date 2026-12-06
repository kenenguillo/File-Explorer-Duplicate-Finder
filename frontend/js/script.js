// ==========================================
// FILE EXPLORER + DUPLICATE FINDER
// Frontend JavaScript
// ==========================================

// LOCAL DEVELOPMENT API
const API_URL = "http://127.0.0.1:5000/api";

// Get HTML elements
const scanButton = document.getElementById("scan-btn");
const mainScanButton = document.getElementById("scan-btn-main");
const directoryInput = document.getElementById("directory-path");
const scanStatus = document.getElementById("scan-status");
const searchInput = document.getElementById("search-input");

const totalFilesElement = document.getElementById("total-files");
const totalFoldersElement = document.getElementById("total-folders");
const totalDuplicatesElement = document.getElementById("total-duplicates");
const totalNodesElement = document.getElementById("total-nodes");

const filesTable = document.getElementById("files-table-body");
const foldersContainer = document.getElementById("folders-container");
const duplicatesContainer = document.getElementById("duplicates-container");
const treeContainer = document.getElementById("tree-container");
const fileCountLabel = document.getElementById("file-count-label");

// Storage Analyzer elements
const totalStorageElement = document.getElementById("total-storage");
const duplicateStorageElement = document.getElementById("duplicate-storage");
const potentialSavingsElement = document.getElementById("potential-savings");
const storageBar = document.getElementById("storage-bar");
const storageSummary = document.getElementById("storage-summary");

let scannedFiles = [];


// ==========================================
// HELPER FUNCTIONS
// ==========================================

// Format file sizes
function formatFileSize(bytes) {
    if (bytes === undefined || bytes === null || !Number.isFinite(Number(bytes))) {
        return "Unknown";
    }

    bytes = Number(bytes);

    if (bytes === 0) {
        return "0 Bytes";
    }

    const units = ["Bytes", "KB", "MB", "GB", "TB"];
    const index = Math.min(
        Math.floor(Math.log(bytes) / Math.log(1024)),
        units.length - 1
    );

    return (
        (bytes / Math.pow(1024, index)).toFixed(2) +
        " " +
        units[index]
    );
}


// Safely create text elements
function createTextElement(tag, text, className = "") {
    const element = document.createElement(tag);
    element.textContent = text ?? "";
    element.className = className;
    return element;
}


// Accept either a direct array or an object containing an array
function getArrayResponse(data, key) {
    if (Array.isArray(data)) {
        return data;
    }

    if (data && Array.isArray(data[key])) {
        return data[key];
    }

    return [];
}


// Get file extension from backend data
function getFileType(file) {
    if (file.file_type) {
        return file.file_type;
    }

    if (file.type) {
        return file.type;
    }

    if (file.name && file.name.includes(".")) {
        return "." + file.name.split(".").pop().toLowerCase();
    }

    return "No extension";
}


// ==========================================
// STORAGE ANALYZER
// ==========================================

function calculateStorageStats(duplicates) {

    // Calculate total size of all scanned files
    const totalStorage = scannedFiles.reduce(
        (total, file) => total + Number(file.size || 0),
        0
    );

    let duplicateStorage = 0;
    let potentialSavings = 0;

    // Calculate duplicate storage and possible savings
    duplicates.forEach(group => {
        const files = group.files || [];

        const groupSizes = files.map(file =>
            Number(file.size || 0)
        );

        // Total size occupied by all duplicate copies
        duplicateStorage += groupSizes.reduce(
            (total, size) => total + size,
            0
        );

        // Keep one copy; the remaining copies are recoverable
        if (groupSizes.length > 1) {
            potentialSavings += groupSizes
                .slice(1)
                .reduce((total, size) => total + size, 0);
        }
    });

    // Update Storage Analyzer cards
    totalStorageElement.textContent = formatFileSize(totalStorage);
    duplicateStorageElement.textContent = formatFileSize(duplicateStorage);
    potentialSavingsElement.textContent = formatFileSize(potentialSavings);

    // Calculate recoverable storage percentage
    const percentage = totalStorage > 0
        ? (potentialSavings / totalStorage) * 100
        : 0;

    // Update progress bar
    storageBar.style.width = percentage + "%";

    // Update summary
    if (totalStorage === 0) {
        storageSummary.textContent = "No storage data available.";
    } else {
        storageSummary.textContent =
            `${percentage.toFixed(2)}% of scanned storage could be recovered from duplicate files.`;
    }
}


// ==========================================
// SCAN FOLDER
// ==========================================

async function scanFolder() {
    const directoryPath = directoryInput.value.trim();

    if (!directoryPath) {
        scanStatus.textContent = "Please enter a folder path first.";
        scanStatus.className = "text-sm text-red-600 mt-3";
        directoryInput.focus();
        return;
    }

    scanButton.disabled = true;
    mainScanButton.disabled = true;

    scanButton.style.opacity = "0.6";
    mainScanButton.style.opacity = "0.6";

    scanStatus.textContent = "Scanning folder... Please wait.";
    scanStatus.className = "text-sm text-blue-600 mt-3";

    try {
        const response = await fetch(`${API_URL}/scan`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                directory_path: directoryPath
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.message ||
                result.error ||
                "Folder scan failed."
            );
        }

        await loadDashboardData(result);

        scanStatus.textContent = "Scan completed successfully!";
        scanStatus.className = "text-sm text-green-600 mt-3";

    } catch (error) {
        console.error("Scan error:", error);

        scanStatus.textContent = "Error: " + error.message;
        scanStatus.className = "text-sm text-red-600 mt-3";

        alert(
            "Unable to scan folder.\n\n" +
            error.message +
            "\n\nMake sure your Flask server is running."
        );

    } finally {
        scanButton.disabled = false;
        mainScanButton.disabled = false;

        scanButton.style.opacity = "1";
        mainScanButton.style.opacity = "1";
    }
}


// ==========================================
// LOAD DASHBOARD DATA
// ==========================================

async function loadDashboardData(scanResult = {}) {
    const [
        filesResponse,
        foldersResponse,
        duplicatesResponse,
        treeResponse
    ] = await Promise.all([
        fetch(`${API_URL}/files`),
        fetch(`${API_URL}/folders`),
        fetch(`${API_URL}/duplicates`),
        fetch(`${API_URL}/tree`)
    ]);

    if (
        !filesResponse.ok ||
        !foldersResponse.ok ||
        !duplicatesResponse.ok ||
        !treeResponse.ok
    ) {
        throw new Error("Could not load all dashboard information.");
    }

    const filesData = await filesResponse.json();
    const foldersData = await foldersResponse.json();
    const duplicatesData = await duplicatesResponse.json();
    const treeData = await treeResponse.json();

    scannedFiles = getArrayResponse(filesData, "files");

    const folders = getArrayResponse(foldersData, "folders");
    const duplicates = getArrayResponse(duplicatesData, "duplicates");

    // Update statistics
    totalFilesElement.textContent =
        scanResult.total_files ?? scannedFiles.length;

    totalFoldersElement.textContent =
        scanResult.total_folders ?? folders.length;

    totalDuplicatesElement.textContent =
        scanResult.total_duplicate_groups ?? duplicates.length;

    totalNodesElement.textContent =
        treeData.total_tree_nodes ??
        scanResult.total_tree_nodes ??
        0;

    fileCountLabel.textContent = scannedFiles.length + " items";

    // Update Storage Analyzer
    calculateStorageStats(duplicates);

    // Save for duplicate filtering & display dashboard sections
    allDuplicateGroups = duplicates;

    displayFiles(scannedFiles);
    displayFolders(folders);
    applyDuplicateFilters();

    if (treeData.tree) {
        displayTree(treeData.tree);
    } else {
        treeContainer.textContent = "No folder structure available.";
    }
}


// ==========================================
// DISPLAY FILES
// ==========================================

function displayFiles(files) {
    filesTable.innerHTML = "";

    if (!files || files.length === 0) {
        const row = document.createElement("tr");

        const cell = createTextElement(
            "td",
            "No files found.",
            "text-center text-gray-400 py-10"
        );

        cell.colSpan = 4;
        row.appendChild(cell);
        filesTable.appendChild(row);

        return;
    }

    files.forEach(file => {
        const row = document.createElement("tr");
        row.className = "file-row";

        // File name
        const nameCell = document.createElement("td");
        nameCell.className = "px-5 py-4";

        const nameWrapper = document.createElement("div");
        nameWrapper.className = "flex items-center gap-3";

        const icon = document.createElement("i");
        icon.className = "fa-solid fa-file text-blue-500";

        const name = createTextElement(
            "span",
            file.name,
            "font-medium text-gray-800"
        );

        nameWrapper.append(icon, name);
        nameCell.appendChild(nameWrapper);

        // File type
        const typeCell = createTextElement(
            "td",
            getFileType(file),
            "px-5 py-4 text-gray-500"
        );

        // File size
        const sizeCell = createTextElement(
            "td",
            formatFileSize(file.size),
            "px-5 py-4 text-gray-500"
        );

        // File location
        const locationCell = createTextElement(
            "td",
            file.path || "Unknown",
            "px-5 py-4 text-gray-500 text-xs"
        );

        row.append(
            nameCell,
            typeCell,
            sizeCell,
            locationCell
        );

        filesTable.appendChild(row);
    });
}


// ==========================================
// DISPLAY FOLDERS
// ==========================================

function displayFolders(folders) {
    foldersContainer.innerHTML = "";

    if (!folders || folders.length === 0) {
        foldersContainer.appendChild(
            createTextElement(
                "p",
                "No folders found.",
                "text-gray-400 text-sm"
            )
        );

        return;
    }

    folders.forEach(folder => {
        const card = document.createElement("div");

        card.className =
            "bg-white border border-gray-200 rounded-xl p-5 hover:border-blue-400 transition";

        const icon = document.createElement("i");
        icon.className =
            "fa-solid fa-folder text-3xl text-blue-500 mb-3";

        const name = createTextElement(
            "h4",
            folder.name,
            "font-semibold text-gray-800"
        );

        const path = createTextElement(
            "p",
            folder.path,
            "text-xs text-gray-400 mt-2 break-all"
        );

        card.append(icon, name, path);
        foldersContainer.appendChild(card);
    });
}
// ==========================================
// DISPLAY DUPLICATE FILES
// ==========================================

function displayDuplicates(duplicates) {
    duplicatesContainer.innerHTML = "";

    if (!duplicates || duplicates.length === 0) {
        const message = document.createElement("div");
        message.className = "text-center text-gray-400 py-6";

        const icon = document.createElement("i");
        icon.className =
            "fa-solid fa-shield-halved text-3xl mb-3";

        const title = createTextElement(
            "p",
            "No duplicate files found."
        );

        message.append(icon, title);
        duplicatesContainer.appendChild(message);

        return;
    }

    duplicates.forEach((group, index) => {
        const groupCard = document.createElement("div");

        groupCard.className =
            "border border-red-100 bg-red-50 rounded-lg p-4 mb-3";

        const heading = createTextElement(
            "h4",
            `Duplicate Group ${index + 1} (${group.count} copies)`,
            "font-semibold text-red-700 mb-2"
        );

        groupCard.appendChild(heading);

        (group.files || []).forEach(file => {
            const fileLine = document.createElement("div");

            fileLine.className =
                "flex items-start gap-2 text-sm text-gray-700 py-1";

            const icon = document.createElement("i");
            icon.className =
                "fa-solid fa-file-circle-exclamation text-red-500 mt-1";

            const fileName = createTextElement(
                "span",
                file.path || file.name,
                "break-all"
            );

            fileLine.append(icon, fileName);
            groupCard.appendChild(fileLine);
        });

        duplicatesContainer.appendChild(groupCard);
    });
}


// ==========================================
// DISPLAY N-ARY TREE
// ==========================================

function displayTree(root) {
    treeContainer.innerHTML = "";

    if (!root) {
        treeContainer.textContent =
            "No folder structure available.";
        return;
    }

    const treeList = document.createElement("ul");
    treeList.className = "pl-2";

    function createTreeNode(node, parentList) {
        const listItem = document.createElement("li");
        listItem.className = "py-1";

        const line = document.createElement("div");
        line.className =
            "flex items-center gap-2 text-sm text-gray-700";

        const icon = document.createElement("i");

        icon.className = node.is_file
            ? "fa-solid fa-file text-gray-400"
            : "fa-solid fa-folder text-blue-500";

        const label = createTextElement(
            "span",
            node.name,
            "break-all"
        );

        line.append(icon, label);
        listItem.appendChild(line);
        parentList.appendChild(listItem);

        if (node.children && node.children.length > 0) {
            const childList = document.createElement("ul");

            childList.className =
                "ml-5 pl-3 border-l border-gray-200";

            node.children.forEach(child => {
                createTreeNode(child, childList);
            });

            listItem.appendChild(childList);
        }
    }

    createTreeNode(root, treeList);
    treeContainer.appendChild(treeList);
}


// ==========================================
// ADVANCED FILE, TYPE & SIZE SEARCHER
// ==========================================

const fileSearchInput = document.getElementById("file-search-input");
const fileTypeFilter = document.getElementById("file-type-filter");
const fileSizeFilter = document.getElementById("file-size-filter");
const clearFileFiltersBtn = document.getElementById("clear-file-filters-btn");

function parseSizeToBytes(rawValue) {
    const match = String(rawValue || "")
        .trim()
        .match(/^(\d+(?:\.\d+)?)\s*(b|kb|mb|gb|tb)?$/i);

    if (!match) return null;

    const amount = parseFloat(match[1]);
    const unit = (match[2] || "b").toLowerCase();
    const multipliers = {
        b: 1,
        kb: 1024,
        mb: 1024 ** 2,
        gb: 1024 ** 3,
        tb: 1024 ** 4
    };

    return amount * (multipliers[unit] || 1);
}

function matchesSizeFilter(fileBytes, rule) {
    if (!rule || rule === "all") return true;

    let expr = rule.trim().toLowerCase();
    if (expr.startsWith("range:")) expr = expr.slice(6);
    else if (expr.startsWith("gt:")) expr = ">" + expr.slice(3);
    else if (expr.startsWith("lt:")) expr = "<" + expr.slice(3);

    // Range like "10mb-500mb" or "1gb-5gb"
    const rangeMatch = expr.match(
        /^(\d+(?:\.\d+)?\s*[kmgbt]?b)\s*-\s*(\d+(?:\.\d+)?\s*[kmgbt]?b)$/i
    );
    if (rangeMatch) {
        const minBytes = parseSizeToBytes(rangeMatch[1]);
        const maxBytes = parseSizeToBytes(rangeMatch[2]);
        return (
            minBytes !== null &&
            maxBytes !== null &&
            fileBytes >= minBytes &&
            fileBytes <= maxBytes
        );
    }

    // Comparison like ">50mb", ">=1gb", "<100mb", "<=500kb"
    const cmpMatch = expr.match(
        /^(>=|<=|>|<)\s*(\d+(?:\.\d+)?\s*[kmgbt]?b)$/i
    );
    if (cmpMatch) {
        const operator = cmpMatch[1];
        const targetBytes = parseSizeToBytes(cmpMatch[2]);
        if (targetBytes === null) return true;

        if (operator === ">") return fileBytes > targetBytes;
        if (operator === ">=") return fileBytes >= targetBytes;
        if (operator === "<") return fileBytes < targetBytes;
        if (operator === "<=") return fileBytes <= targetBytes;
    }

    return true;
}

function getNormalizedExtension(file) {
    return getFileType(file).replace(/^\./, "").toLowerCase();
}

function applyFileFilters() {
    const topTerm = (searchInput?.value || "").trim().toLowerCase();
    const localTerm = (fileSearchInput?.value || "").trim().toLowerCase();
    const combinedQuery = `${topTerm} ${localTerm}`.trim();

    const selectedType = fileTypeFilter?.value || "all";
    const selectedSize = fileSizeFilter?.value || "all";

    const allowedExtensions =
        selectedType === "all"
            ? null
            : selectedType.split(",").map(ext => ext.trim().toLowerCase());

    const tokens = combinedQuery.split(/\s+/).filter(Boolean);

    const filteredFiles = scannedFiles.filter(file => {
        const name = (file.name || "").toLowerCase();
        const path = (file.path || "").toLowerCase();
        const ext = getNormalizedExtension(file);
        const fileBytes = Number(file.size || 0);

        if (allowedExtensions && !allowedExtensions.includes(ext)) {
            return false;
        }

        if (!matchesSizeFilter(fileBytes, selectedSize)) {
            return false;
        }

        for (const token of tokens) {
            // Size expression typed right in the search box, e.g. >100mb, <2gb, 10mb-200mb
            if (
                /^(>=|<=|>|<)\d/i.test(token) ||
                /^\d+(?:\.\d+)?[kmgbt]?b-\d+(?:\.\d+)?[kmgbt]?b$/i.test(token)
            ) {
                if (!matchesSizeFilter(fileBytes, token)) return false;
            }
            // Extension typed with a leading dot, e.g. .pdf, .png, .docx
            else if (token.startsWith(".")) {
                const targetExt = token.slice(1);
                if (ext !== targetExt && !name.endsWith(token)) return false;
            }
            // General name, extension, or folder path search
            else {
                if (
                    !name.includes(token) &&
                    !ext.includes(token) &&
                    !path.includes(token)
                ) {
                    return false;
                }
            }
        }

        return true;
    });

    displayFiles(filteredFiles);
    fileCountLabel.textContent =
        filteredFiles.length === scannedFiles.length
            ? `${filteredFiles.length} items`
            : `${filteredFiles.length} of ${scannedFiles.length} items`;
}

searchInput?.addEventListener("input", applyFileFilters);
fileSearchInput?.addEventListener("input", applyFileFilters);
fileTypeFilter?.addEventListener("change", applyFileFilters);
fileSizeFilter?.addEventListener("change", applyFileFilters);

clearFileFiltersBtn?.addEventListener("click", () => {
    if (searchInput) searchInput.value = "";
    if (fileSearchInput) fileSearchInput.value = "";
    if (fileTypeFilter) fileTypeFilter.value = "all";
    if (fileSizeFilter) fileSizeFilter.value = "all";
    applyFileFilters();
});


// ==========================================
// DUPLICATE FILES SEARCHER & FILTERS
// ==========================================

const dupSearchInput = document.getElementById("dup-search-input");
const dupTypeFilter = document.getElementById("dup-type-filter");
const dupSizeFilter = document.getElementById("dup-size-filter");
const dupResetBtn = document.getElementById("dup-reset-btn");

let allDuplicateGroups = [];

function matchesDupType(file, selectedType) {
    if (!selectedType || selectedType === "all") return true;

    const ext = getNormalizedExtension(file);
    const allowed = selectedType.split(",").map(item => item.trim().toLowerCase());

    if (selectedType === "other") {
        const known = ["pdf", "doc", "docx", "txt", "rtf", "odt", "png", "jpg", "jpeg", "gif", "webp", "mp4", "mkv", "avi", "mov", "zip", "rar", "7z"];
        return !known.includes(ext);
    }

    return allowed.includes(ext);
}

function getFilteredDuplicates() {
    const query = (dupSearchInput?.value || "").trim().toLowerCase();
    const typeVal = dupTypeFilter?.value || "all";
    const sizeVal = dupSizeFilter?.value || "all";
    const tokens = query.split(/\s+/).filter(Boolean);

    return allDuplicateGroups
        .map(group => {
            const matchingFiles = (group.files || []).filter(file => {
                const name = (file.name || "").toLowerCase();
                const path = (file.path || "").toLowerCase();
                const ext = getNormalizedExtension(file);
                const fileBytes = Number(file.size || 0);

                if (!matchesDupType(file, typeVal)) return false;
                if (!matchesSizeFilter(fileBytes, sizeVal)) return false;

                for (const token of tokens) {
                    if (
                        /^(>=|<=|>|<)\d/i.test(token) ||
                        /^\d+(?:\.\d+)?[kmgbt]?b-\d+(?:\.\d+)?[kmgbt]?b$/i.test(token)
                    ) {
                        if (!matchesSizeFilter(fileBytes, token)) return false;
                    } else if (token.startsWith(".")) {
                        const targetExt = token.slice(1);
                        if (ext !== targetExt && !name.endsWith(token)) return false;
                    } else if (
                        !name.includes(token) &&
                        !ext.includes(token) &&
                        !path.includes(token)
                    ) {
                        return false;
                    }
                }

                return true;
            });

            if (matchingFiles.length === 0) return null;

            return {
                ...group,
                files: matchingFiles,
                count: matchingFiles.length
            };
        })
        .filter(Boolean);
}

function applyDuplicateFilters() {
    displayDuplicates(getFilteredDuplicates());
}

dupSearchInput?.addEventListener("input", applyDuplicateFilters);
dupTypeFilter?.addEventListener("change", applyDuplicateFilters);
dupSizeFilter?.addEventListener("change", applyDuplicateFilters);

dupResetBtn?.addEventListener("click", () => {
    if (dupSearchInput) dupSearchInput.value = "";
    if (dupTypeFilter) dupTypeFilter.value = "all";
    if (dupSizeFilter) dupSizeFilter.value = "all";
    applyDuplicateFilters();
});
// ==========================================
// BUTTON EVENTS
// ==========================================

scanButton.addEventListener("click", scanFolder);
mainScanButton.addEventListener("click", scanFolder);

// Press Enter to start scanning
directoryInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        scanFolder();
    }
});


// ==========================================
// PERSONAL VAULT
// ==========================================

const VAULT_API_URL = `${window.location.origin}/api`;
let currentVaultPin = "";
let isVaultSetupMode = false;
let isVaultResetMode = false;

function getVaultPrimaryActionButton() {
    const pinSection = document.getElementById("pin-section");
    if (!pinSection) return null;
    return pinSection.querySelector("button[type='submit']") || pinSection.querySelector("button");
}

function setVaultResetFieldsVisible(show) {
    const resetFields = document.getElementById("vault-reset-fields");
    const accountPasswordInput = document.getElementById("vault-account-password");
    const toggleBtn = document.getElementById("vault-reset-toggle-btn");

    if (resetFields) {
        resetFields.style.display = show ? "block" : "none";
    }
    if (!show && accountPasswordInput) {
        accountPasswordInput.value = "";
    }
    if (toggleBtn) {
        toggleBtn.textContent = show ? "Cancel reset" : "Forgot PIN? Reset it";
    }
}

function toggleVaultResetMode() {
    const pinInput = document.getElementById("vault-pin-input");
    const pinError = document.getElementById("pin-error");
    const pinSection = document.getElementById("pin-section");
    const promptText = pinSection ? pinSection.querySelector("p") : null;
    const actionButton = getVaultPrimaryActionButton();

    isVaultResetMode = !isVaultResetMode;
    if (pinError) pinError.textContent = "";
    if (pinInput) pinInput.value = "";

    if (isVaultResetMode) {
        setVaultResetFieldsVisible(true);
        if (promptText) {
            promptText.textContent = "Enter a new PIN (4+ chars) and your account password:";
        }
        if (actionButton) {
            actionButton.textContent = "Reset PIN";
        }
    } else {
        setVaultResetFieldsVisible(false);
        if (promptText) {
            promptText.textContent = isVaultSetupMode
                ? "First time here: create your own 4-digit PIN:"
                : "Enter your 4-digit PIN to unlock:";
        }
        if (actionButton) {
            actionButton.textContent = isVaultSetupMode ? "Set PIN & Unlock" : "Unlock";
        }
    }
}

async function parseJsonSafe(response) {
    const text = await response.text();
    try {
        return JSON.parse(text);
    } catch {
        throw new Error(`Server returned HTTP ${response.status} (non-JSON): ${text.slice(0, 120)}`);
    }
}

async function openVaultModal() {
    const modal = document.getElementById("vault-modal");
    const pinInput = document.getElementById("vault-pin-input");
    const pinError = document.getElementById("pin-error");
    const pinSection = document.getElementById("pin-section");
    const vaultContent = document.getElementById("vault-content");

    if (!modal) return;

    currentVaultPin = "";
    isVaultSetupMode = false;
    isVaultResetMode = false;

    if (pinInput) {
        pinInput.value = "";
        pinInput.placeholder = "••••";
    }
    if (pinError) pinError.textContent = "";
    if (pinSection) pinSection.style.display = "block";
    if (vaultContent) vaultContent.style.display = "none";

    setVaultResetFieldsVisible(false);

    const promptText = pinSection ? pinSection.querySelector("p") : null;
    const actionButton = getVaultPrimaryActionButton();

    if (promptText) promptText.textContent = "Checking vault status...";
    if (actionButton) {
        actionButton.textContent = "Unlock";
        actionButton.disabled = true;
    }

    modal.style.display = "flex";

    try {
        const res = await fetch(`${VAULT_API_URL}/vault/status`, {
            credentials: "include"
        });
        const data = await parseJsonSafe(res);

        if (!res.ok || data.success === false) {
            throw new Error(data.error || "Could not check vault status.");
        }

        if (!data.has_pin) {
            isVaultSetupMode = true;
            if (promptText) {
                promptText.textContent = "First time here: create your own 4-digit PIN:";
            }
            if (actionButton) actionButton.textContent = "Set PIN & Unlock";
        } else {
            isVaultSetupMode = false;
            if (promptText) {
                promptText.textContent = "Enter your 4-digit PIN to unlock:";
            }
            if (actionButton) actionButton.textContent = "Unlock";
        }
    } catch (err) {
        if (promptText) promptText.textContent = "Enter your 4-digit PIN to unlock:";
        if (pinError) pinError.textContent = err.message;
    } finally {
        if (actionButton) actionButton.disabled = false;
    }
}

function closeVaultModal() {
    const modal = document.getElementById("vault-modal");
    if (modal) {
        modal.style.display = "none";
    }
    currentVaultPin = "";
    isVaultSetupMode = false;
    isVaultResetMode = false;
    setVaultResetFieldsVisible(false);
}

async function loadVaultFiles(pin) {
    const fileList = document.getElementById("vault-file-list");
    if (!fileList) return;

    fileList.innerHTML = "<li>Loading vault files...</li>";

    const response = await fetch(`${VAULT_API_URL}/vault/files`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ pin })
    });

    const data = await parseJsonSafe(response);

    if (!response.ok || data.success === false) {
        throw new Error(data.error || data.message || "Unable to unlock vault.");
    }

    const files = data.files || [];
    fileList.innerHTML = "";

    if (files.length === 0) {
        const emptyItem = document.createElement("li");
        emptyItem.textContent = "No secured files in the vault yet.";
        fileList.appendChild(emptyItem);
        return;
    }

    files.forEach((item) => {
        const filename = typeof item === "string"
            ? item
            : (item.name || item.filename || "");

        const li = document.createElement("li");
        li.style.display = "flex";
        li.style.alignItems = "center";
        li.style.justifyContent = "space-between";
        li.style.gap = "12px";
        li.style.padding = "10px 0";
        li.style.borderBottom = "1px solid #e5e7eb";

        const name = document.createElement("span");
        name.textContent = filename || "Unknown file";
        name.style.minWidth = "0";
        name.style.flex = "1";
        name.style.overflowWrap = "anywhere";

        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.textContent = "Delete";
        deleteButton.className = "vault-delete-btn";
        deleteButton.style.flexShrink = "0";
        deleteButton.style.padding = "7px 12px";
        deleteButton.style.border = "none";
        deleteButton.style.borderRadius = "7px";
        deleteButton.style.backgroundColor = "#dc2626";
        deleteButton.style.color = "#ffffff";
        deleteButton.style.fontSize = "13px";
        deleteButton.style.fontWeight = "600";
        deleteButton.style.cursor = "pointer";

        deleteButton.addEventListener("mouseenter", () => {
            deleteButton.style.backgroundColor = "#b91c1c";
        });
        deleteButton.addEventListener("mouseleave", () => {
            deleteButton.style.backgroundColor = "#dc2626";
        });
        deleteButton.addEventListener("click", () => {
            deleteVaultFile(filename, deleteButton);
        });

        li.append(name, deleteButton);
        fileList.appendChild(li);
    });
}

async function deleteVaultFile(filename, button) {
    if (!filename) {
        alert("Could not identify the selected vault file.");
        return;
    }

    const confirmed = window.confirm(
        `Are you sure you want to permanently delete "${filename}" from your Personal Vault?`
    );
    if (!confirmed) return;

    if (!currentVaultPin) {
        alert("Your Vault PIN is not available. Please unlock the vault again.");
        return;
    }

    if (button) {
        button.disabled = true;
        button.textContent = "Deleting...";
        button.style.opacity = "0.6";
        button.style.cursor = "not-allowed";
    }

    try {
        const response = await fetch(`${VAULT_API_URL}/vault/delete`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ filename, pin: currentVaultPin })
        });

        const data = await parseJsonSafe(response);
        if (!response.ok || data.success === false) {
            throw new Error(data.error || data.message || "Could not delete the file.");
        }

        await loadVaultFiles(currentVaultPin);
        alert(data.message || `${filename} was deleted from your Personal Vault.`);
    } catch (error) {
        alert(error.message || "Could not delete the secured file.");
        if (button) {
            button.disabled = false;
            button.textContent = "Delete";
            button.style.opacity = "1";
            button.style.cursor = "pointer";
        }
    }
}

async function verifyVaultPin() {
    const pinInput = document.getElementById("vault-pin-input");
    const pinError = document.getElementById("pin-error");
    const pinSection = document.getElementById("pin-section");
    const vaultContent = document.getElementById("vault-content");

    const pin = pinInput ? pinInput.value.trim() : "";
    if (!pin) {
        if (pinError) pinError.textContent = "Please enter a PIN.";
        return;
    }

    if (pin.length < 4) {
        if (pinError) pinError.textContent = "PIN must be at least 4 characters.";
        return;
    }

    if (pinError) pinError.textContent = "";

    try {
        if (isVaultResetMode) {
            const accountPasswordInput = document.getElementById("vault-account-password");
            const accountPassword = accountPasswordInput ? accountPasswordInput.value : "";

            if (!accountPassword) {
                if (pinError) pinError.textContent = "Please enter your account password to reset the PIN.";
                return;
            }

            const resetRes = await fetch(`${VAULT_API_URL}/vault/reset-pin`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({
                    new_pin: pin,
                    account_password: accountPassword
                })
            });
            const resetData = await parseJsonSafe(resetRes);

            if (!resetRes.ok || resetData.success === false) {
                throw new Error(resetData.error || resetData.message || "Could not reset Vault PIN.");
            }

            isVaultResetMode = false;
            isVaultSetupMode = false;
            setVaultResetFieldsVisible(false);
        } else if (isVaultSetupMode) {
            const setRes = await fetch(`${VAULT_API_URL}/vault/set-pin`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ pin })
            });
            const setData = await parseJsonSafe(setRes);

            if (!setRes.ok || setData.success === false) {
                throw new Error(setData.error || setData.message || "Could not save PIN.");
            }
            isVaultSetupMode = false;
        }

        await loadVaultFiles(pin);
        currentVaultPin = pin;
        if (pinSection) pinSection.style.display = "none";
        if (vaultContent) vaultContent.style.display = "block";
    } catch (err) {
        if (pinError) pinError.textContent = err.message;
    }
}

async function uploadToVault() {
    const fileInput = document.getElementById("vault-file-input");
    const pinError = document.getElementById("pin-error");

    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
        alert("Please select a file to upload.");
        return;
    }

    if (!currentVaultPin) {
        alert("Vault PIN is missing. Please reopen the vault and enter your PIN.");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    formData.append("pin", currentVaultPin);

    try {
        const response = await fetch(`${VAULT_API_URL}/vault/upload`, {
            method: "POST",
            credentials: "include",
            body: formData
        });

        const data = await parseJsonSafe(response);

        if (!response.ok || data.success === false) {
            throw new Error(data.error || data.message || "Vault upload failed.");
        }

        fileInput.value = "";
        if (pinError) pinError.textContent = "";
        await loadVaultFiles(currentVaultPin);
        alert("File secured in Personal Vault.");
    } catch (err) {
        alert(err.message);
    }
}


// ==========================================
// INITIAL MESSAGE
// ==========================================

console.log("File Explorer JavaScript loaded successfully.");