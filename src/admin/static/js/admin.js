// Admin Dashboard JavaScript Utilities

// Format numbers with commas
function formatNumber(num) {
    return num.toLocaleString();
}

// Format timestamps
function formatTimestamp(iso) {
    const date = new Date(iso);
    return date.toLocaleString();
}

// API helper
async function apiCall(endpoint) {
    try {
        const response = await fetch(endpoint);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API Error:', error);
        return { error: error.message };
    }
}
