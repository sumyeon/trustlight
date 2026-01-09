// TrustLight Content Script

// Normalize helper: consistent with background.js
const normalize = (url) => {
    try {
        if (!url.startsWith('http')) url = 'https://' + url;
        const urlObj = new URL(url);
        let hostname = urlObj.hostname.toLowerCase();
        if (hostname.startsWith('www.')) hostname = hostname.slice(4);

        let pathname = urlObj.pathname;
        if (pathname.endsWith('/') && pathname.length > 1) pathname = pathname.slice(0, -1);

        return {
            full: hostname + pathname,
            host: hostname
        };
    } catch (e) {
        return { full: url, host: url };
    }
};

function showTrafficLight(score) {
    if (document.getElementById('trustlight-overlay')) return;

    const overlay = document.createElement('div');
    overlay.id = 'trustlight-overlay';

    let color = '#2ecc71'; // Green
    let text = 'Safe';
    if (score < 34) {
        color = '#e74c3c'; // Red
        text = 'DANGEROUS';
    } else if (score < 67) {
        color = '#f1c40f'; // Yellow
        text = 'Caution';
    }

    overlay.innerHTML = `
        <div class="trustlight-container">
            <div class="trustlight-signal" style="background-color: ${color}; box-shadow: 0 0 20px ${color};"></div>
            <div class="trustlight-text" style="color: ${color};">${text} Site (Score: ${score})</div>
            <button id="trustlight-close">×</button>
        </div>
    `;

    document.body.appendChild(overlay);

    document.getElementById('trustlight-close').addEventListener('click', () => {
        overlay.remove();
    });
}

const current = normalize(window.location.href);
console.log("TrustLight: Checking...", current);

// Check storage
chrome.storage.local.get(['verifiedSites'], (result) => {
    const sites = result.verifiedSites || {};

    let score = null;

    // Priority 1: Exact Match of Normalized Full URL (e.g. site.com/phishing)
    if (sites[current.full] !== undefined) {
        score = sites[current.full];
        console.log("TrustLight: Match Found (Full Path):", current.full);
    }
    // Priority 2: Hostname Match (e.g. site.com) - covers all pages if domain is banned
    else if (sites[current.host] !== undefined) {
        score = sites[current.host];
        console.log("TrustLight: Match Found (Hostname):", current.host);
    }
    // Debug
    else {
        console.log("TrustLight: No match found for", current);
    }

    if (score !== null) {
        showTrafficLight(score);
    }
});
