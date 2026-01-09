document.addEventListener('DOMContentLoaded', () => {
    const statusDiv = document.getElementById('status');
    const syncBtn = document.getElementById('syncBtn');

    function updateStatus() {
        chrome.storage.local.get(['lastUpdated', 'siteCount', 'verifiedSites'], (result) => {
            // Use explicit count if available, otherwise fallback to map size (backwards compat)
            const count = result.siteCount !== undefined ? result.siteCount : (result.verifiedSites ? Object.keys(result.verifiedSites).length : 0);
            const date = result.lastUpdated ? new Date(result.lastUpdated).toLocaleTimeString() : 'Never';
            statusDiv.innerHTML = `Protected Sites: ${count}<br>Last Synced: ${date}`;
        });
    }

    syncBtn.addEventListener('click', () => {
        statusDiv.textContent = "Syncing...";
        chrome.runtime.sendMessage({ action: "forceSync" }, (response) => {
            if (response && response.success) {
                updateStatus();
                // feedback
                syncBtn.textContent = "Synced!";
                setTimeout(() => syncBtn.textContent = "Update Database", 2000);
            } else {
                statusDiv.textContent = "Sync Failed";
            }
        });
    });

    updateStatus();
});
