// Use fetch to get data from our Flask API or directly from Supabase via REST
// For simplicity and to avoid exposing Supabase keys in the extension if possible (though we have anon key),
// let's fetch from our public Flask endpoint or Supabase.
// Using Supabase REST API directly is lighter.

const SUPABASE_URL = "https://dqqpzzblhpgjortlmusy.supabase.co";
const SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImRxcXB6emJsaHBnam9ydGxtdXN5Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3Njc5MDI5OTAsImV4cCI6MjA4MzQ3ODk5MH0.vYf3eAxtz844E5-IxsQ9o1kspBHclFnPlDvZA34Ku-M";

async function fetchVerifiedSites() {
    try {
        const response = await fetch(`${SUPABASE_URL}/rest/v1/verified_sites?select=*`, {
            headers: {
                "apikey": SUPABASE_ANON_KEY,
                "Authorization": `Bearer ${SUPABASE_ANON_KEY}`
            }
        });
        if (!response.ok) throw new Error("Failed to fetch sites");
        const sites = await response.json();

        // Helper to normalize URLs for storage keys
        const normalize = (url) => {
            try {
                if (!url.startsWith('http')) url = 'https://' + url;
                const urlObj = new URL(url);
                let hostname = urlObj.hostname.toLowerCase();
                if (hostname.startsWith('www.')) hostname = hostname.slice(4);

                let pathname = urlObj.pathname;
                if (pathname.endsWith('/') && pathname.length > 1) pathname = pathname.slice(0, -1);

                return hostname + pathname;
            } catch (e) {
                return url.replace(/^https?:\/\//, '').replace(/^www\./, '');
            }
        };

        const siteCount = sites.length;
        const siteMap = {};

        sites.forEach(site => {
            // 1. Store the exact normalized path
            const cleanKey = normalize(site.url);
            siteMap[cleanKey] = site.score;

            // 2. If it is a root domain, ensure just the hostname is mapped 
            // This is critical for the "Priority 2: Hostname Match" in content.js
            try {
                const urlObj = new URL(site.url.startsWith('http') ? site.url : 'https://' + site.url);
                if (urlObj.pathname === '/' || urlObj.pathname === '') {
                    let hostname = urlObj.hostname.toLowerCase();
                    if (hostname.startsWith('www.')) hostname = hostname.slice(4);
                    siteMap[hostname] = site.score;
                }
            } catch (e) { }
        });

        // Save explicit 'siteCount' alongside the map
        await chrome.storage.local.set({
            verifiedSites: siteMap,
            siteCount: siteCount,
            lastUpdated: Date.now()
        });
        console.log(`TrustLight: Synced ${siteCount} sites. Map size: ${Object.keys(siteMap).length}`);
        return true; // Return success status
    } catch (error) {
        console.error("TrustLight: Error updating sites", error);
        return false;
    }
}

// Update on install and every 5 minutes
chrome.runtime.onInstalled.addListener(() => {
    fetchVerifiedSites();
    // Create alarm
    chrome.alarms.create("syncSites", { periodInMinutes: 5 });
});

chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === "syncSites") {
        fetchVerifiedSites();
    }
});

// Also listen for messages from content script if it needs immediate check (though we use local storage)
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "checkUrl") {
        const urlObj = new URL(request.url);
        // Check exact match first
        let urlToCheck = request.url;
        if (urlToCheck.endsWith('/')) urlToCheck = urlToCheck.slice(0, -1);

        chrome.storage.local.get(['verifiedSites'], (result) => {
            const sites = result.verifiedSites || {};
            const score = sites[urlToCheck];
            sendResponse({ score: score });
        });
        return true; // async response
    } else if (request.action === "forceSync") {
        fetchVerifiedSites().then((success) => {
            sendResponse({ success: success });
        });
        return true;
    }
});
