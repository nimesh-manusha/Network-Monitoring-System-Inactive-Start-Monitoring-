// Network Monitoring Dashboard JavaScript

const API_BASE_URL = (() => {
    const explicit = window.API_BASE_URL || window.__API_BASE_URL__;
    if (explicit) {
        return explicit.replace(/\/+$/, '');
    }
    const origin = window.location.origin;
    if (!origin || origin === 'null' || origin.startsWith('file:')) {
        return 'http://localhost:5000/api';
    }
    return `${origin.replace(/\/$/, '')}/api`;
})();

let apiConnectionWarningShown = false;

// State
let monitoringActive = false;
let autoRefreshInterval = null;
let speedTestInProgress = false;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    loadDevices();
    loadMonitoringStatus();
    loadAlerts();
    
    // Auto-refresh every 30 seconds
    startAutoRefresh(30000);
});

// Event Listeners
function initializeEventListeners() {
    // Add Device Modal
    document.getElementById('addDeviceBtn').addEventListener('click', () => {
        showModal('addDeviceModal');
    });
    
    document.getElementById('cancelAddDevice').addEventListener('click', () => {
        hideModal('addDeviceModal');
    });
    
    document.getElementById('addDeviceForm').addEventListener('submit', handleAddDevice);
    
    // Monitoring Controls
    document.getElementById('toggleMonitoring').addEventListener('click', toggleMonitoring);
    document.getElementById('refreshAll').addEventListener('click', refreshAllDevices);
    
    // Alerts
    document.getElementById('dismissAllAlerts').addEventListener('click', dismissAllAlerts);

    // Speed Test Controls
    document.getElementById('speedTestFull').addEventListener('click', () => runSpeedTest('full'));
    document.getElementById('speedTestLite').addEventListener('click', () => runSpeedTest('download-only'));
    
    // Modal close buttons
    document.querySelectorAll('.close').forEach(closeBtn => {
        closeBtn.addEventListener('click', (e) => {
            const modal = e.target.closest('.modal');
            hideModal(modal.id);
        });
    });
    
    // Close modal on outside click
    window.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal')) {
            hideModal(e.target.id);
        }
    });
}

// API Functions
async function apiRequest(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        const isJson = response.headers.get('content-type')?.includes('application/json');
        const payload = isJson ? await response.json() : await response.text();

        if (!response.ok) {
            const message = isJson && payload?.error ? payload.error : `Request failed with status ${response.status}`;
            throw new Error(message);
        }

        if (isJson && payload && payload.success === false) {
            throw new Error(payload.error || 'Request failed');
        }

        apiConnectionWarningShown = false;
        return payload;
    } catch (error) {
        console.error('API Error:', error);
        let message = error.message || 'Request failed';
        const failedToFetch = error.name === 'TypeError' && message === 'Failed to fetch';
        if (failedToFetch) {
            message = `Unable to reach the API at ${API_BASE_URL}. Please ensure the backend server is running.`;
            if (!apiConnectionWarningShown) {
                showNotification(message, 'error', 8000);
                apiConnectionWarningShown = true;
            }
        } else {
            showNotification(message, 'error');
        }
        throw error;
    }
}

// Device Functions
async function loadDevices() {
    try {
        const result = await apiRequest('/devices');
        displayDevices(result.devices);
        updateStatistics(result.devices);
    } catch (error) {
        console.error('Failed to load devices:', error);
    }
}

function displayDevices(devices) {
    const grid = document.getElementById('devicesGrid');
    const noDevices = document.getElementById('noDevices');
    
    if (!devices || devices.length === 0) {
        grid.innerHTML = '';
        noDevices.style.display = 'block';
        return;
    }
    
    noDevices.style.display = 'none';
    grid.innerHTML = devices.map(device => createDeviceCard(device)).join('');
    
    // Add event listeners to device cards
    document.querySelectorAll('.device-card').forEach(card => {
        card.addEventListener('click', (e) => {
            if (!e.target.closest('.device-actions')) {
                showDeviceDetails(card.dataset.deviceId);
            }
        });
    });
    
    // Add event listeners to action buttons
    document.querySelectorAll('.btn-ping').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            pingDevice(btn.dataset.deviceId);
        });
    });
    
    document.querySelectorAll('.btn-delete').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            deleteDevice(btn.dataset.deviceId);
        });
    });
}

function createDeviceCard(device) {
    const status = device.current_status || 'UNKNOWN';
    const statusClass = status.toLowerCase();
    const lastCheck = device.last_check ? new Date(device.last_check).toLocaleString() : 'Never';
    const uptime = device.uptime_percentage ? device.uptime_percentage.toFixed(1) : '0.0';
    
    // Calculate average response time from recent checks
    let responseTime = '-';
    if (device.last_check && status === 'UP') {
        // This would need to be fetched from logs, showing placeholder
        responseTime = 'N/A';
    }
    
    return `
        <div class="device-card status-${statusClass}" data-device-id="${device.id}">
            <div class="device-header">
                <div class="device-info">
                    <h3>${escapeHtml(device.name)}</h3>
                    <div class="device-ip">${escapeHtml(device.ip_address)}</div>
                </div>
                <span class="device-status ${statusClass}">${status}</span>
            </div>
            
            <div class="device-metrics">
                <div class="metric">
                    <div class="metric-label">Uptime</div>
                    <div class="metric-value">${uptime}%</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Last Check</div>
                    <div class="metric-value" style="font-size: 0.85rem;">${lastCheck}</div>
                </div>
            </div>
            
            <div class="device-footer">
                <div class="device-type">${escapeHtml(device.device_type || 'Unknown')}</div>
                <div class="device-actions">
                    <button class="btn btn-primary btn-sm btn-ping" data-device-id="${device.id}">
                        🔄 Ping
                    </button>
                    <button class="btn btn-danger btn-sm btn-delete" data-device-id="${device.id}">
                        🗑️
                    </button>
                </div>
            </div>
        </div>
    `;
}

async function handleAddDevice(e) {
    e.preventDefault();
    
    const name = document.getElementById('deviceName').value;
    const ip_address = document.getElementById('deviceIP').value;
    const device_type = document.getElementById('deviceType').value;
    const description = document.getElementById('deviceDescription').value;
    
    try {
        await apiRequest('/devices', 'POST', {
            name,
            ip_address,
            device_type,
            description
        });
        
        showNotification('Device added successfully', 'success');
        hideModal('addDeviceModal');
        document.getElementById('addDeviceForm').reset();
        loadDevices();
    } catch (error) {
        console.error('Failed to add device:', error);
    }
}

async function pingDevice(deviceId) {
    try {
        showNotification('Pinging device...', 'info');
        const result = await apiRequest(`/ping/${deviceId}`, 'POST');
        
        const status = result.result.status;
        const message = status === 'UP' 
            ? `Device is UP (${result.result.response_time.toFixed(2)}ms)`
            : `Device is ${status}`;
        
        showNotification(message, status === 'UP' ? 'success' : 'error');
        loadDevices();
    } catch (error) {
        console.error('Failed to ping device:', error);
    }
}

async function deleteDevice(deviceId) {
    if (!confirm('Are you sure you want to delete this device?')) {
        return;
    }
    
    try {
        await apiRequest(`/devices/${deviceId}`, 'DELETE');
        showNotification('Device deleted successfully', 'success');
        loadDevices();
    } catch (error) {
        console.error('Failed to delete device:', error);
    }
}

async function refreshAllDevices() {
    try {
        showNotification('Pinging all devices...', 'info');
        await apiRequest('/ping-all', 'POST');
        showNotification('All devices pinged successfully', 'success');
        loadDevices();
    } catch (error) {
        console.error('Failed to ping all devices:', error);
    }
}

// Device Details Modal
async function showDeviceDetails(deviceId) {
    try {
        const [deviceResult, logsResult, statsResult] = await Promise.all([
            apiRequest(`/devices/${deviceId}`),
            apiRequest(`/devices/${deviceId}/logs?limit=10`),
            apiRequest(`/devices/${deviceId}/statistics?hours=24`)
        ]);
        
        const device = deviceResult.device;
        const logs = logsResult.logs;
        const stats = statsResult.statistics;
        
        document.getElementById('deviceDetailsTitle').textContent = device.name;
        document.getElementById('deviceDetailsContent').innerHTML = createDeviceDetailsHTML(device, logs, stats);
        
        showModal('deviceDetailsModal');
    } catch (error) {
        console.error('Failed to load device details:', error);
    }
}

function createDeviceDetailsHTML(device, logs, stats) {
    const status = device.status || {};
    
    return `
        <div class="device-details-grid">
            <div class="detail-item">
                <div class="detail-label">IP Address</div>
                <div class="detail-value">${escapeHtml(device.ip_address)}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Device Type</div>
                <div class="detail-value">${escapeHtml(device.device_type || 'Unknown')}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Current Status</div>
                <div class="detail-value">
                    <span class="device-status ${(status.current_status || 'unknown').toLowerCase()}">
                        ${status.current_status || 'UNKNOWN'}
                    </span>
                </div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Uptime (24h)</div>
                <div class="detail-value">${stats.uptime_percentage ? stats.uptime_percentage.toFixed(2) : '0'}%</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Avg Response Time</div>
                <div class="detail-value">${stats.avg_response_time ? stats.avg_response_time.toFixed(2) + ' ms' : 'N/A'}</div>
            </div>
            <div class="detail-item">
                <div class="detail-label">Avg Packet Loss</div>
                <div class="detail-value">${stats.avg_packet_loss ? stats.avg_packet_loss.toFixed(2) + '%' : 'N/A'}</div>
            </div>
        </div>
        
        ${device.description ? `
            <div class="detail-item" style="margin-top: 20px;">
                <div class="detail-label">Description</div>
                <div class="detail-value">${escapeHtml(device.description)}</div>
            </div>
        ` : ''}
        
        <div class="logs-section">
            <h3>Recent Logs (Last 10)</h3>
            <table class="logs-table">
                <thead>
                    <tr>
                        <th>Timestamp</th>
                        <th>Status</th>
                        <th>Response Time</th>
                        <th>Packet Loss</th>
                    </tr>
                </thead>
                <tbody>
                    ${logs.map(log => `
                        <tr>
                            <td>${new Date(log.timestamp).toLocaleString()}</td>
                            <td>
                                <span class="device-status ${log.status.toLowerCase()}">
                                    ${log.status}
                                </span>
                            </td>
                            <td>${log.response_time ? log.response_time.toFixed(2) + ' ms' : '-'}</td>
                            <td>${log.packet_loss !== null ? log.packet_loss.toFixed(1) + '%' : '-'}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

// Monitoring Functions
async function loadMonitoringStatus() {
    try {
        const result = await apiRequest('/monitoring/status');
        monitoringActive = result.active;
        updateMonitoringUI();
    } catch (error) {
        console.error('Failed to load monitoring status:', error);
    }
}

async function toggleMonitoring() {
    try {
        if (monitoringActive) {
            await apiRequest('/monitoring/stop', 'POST');
            showNotification('Background monitoring stopped', 'info');
        } else {
            await apiRequest('/monitoring/start', 'POST', { interval: 60 });
            showNotification('Background monitoring started', 'success');
        }
        
        await loadMonitoringStatus();
    } catch (error) {
        console.error('Failed to toggle monitoring:', error);
    }
}

function updateMonitoringUI() {
    const statusBadge = document.getElementById('monitoringStatus');
    const toggleBtn = document.getElementById('toggleMonitoring');
    
    if (monitoringActive) {
        statusBadge.textContent = 'Active';
        statusBadge.className = 'status-badge active';
        toggleBtn.textContent = 'Stop Monitoring';
        toggleBtn.className = 'btn btn-danger';
    } else {
        statusBadge.textContent = 'Inactive';
        statusBadge.className = 'status-badge inactive';
        toggleBtn.textContent = 'Start Monitoring';
        toggleBtn.className = 'btn btn-primary';
    }
}

// Alerts Functions
async function loadAlerts() {
    try {
        const result = await apiRequest('/alerts');
        displayAlerts(result.alerts);
    } catch (error) {
        console.error('Failed to load alerts:', error);
    }
}

function displayAlerts(alerts) {
    const section = document.getElementById('alertsSection');
    const list = document.getElementById('alertsList');
    
    if (!alerts || alerts.length === 0) {
        section.style.display = 'none';
        return;
    }
    
    section.style.display = 'block';
    list.innerHTML = alerts.map(alert => `
        <div class="alert-item">
            <div class="alert-info">
                <div class="alert-device">${escapeHtml(alert.device_name)} (${escapeHtml(alert.ip_address)})</div>
                <div class="alert-message">${escapeHtml(alert.message)}</div>
                <div class="alert-time" style="font-size: 12px; color: #9ca3af; margin-top: 4px;">
                    ${new Date(alert.timestamp).toLocaleString()}
                </div>
            </div>
            <button class="btn btn-sm btn-secondary" onclick="acknowledgeAlert(${alert.id})">
                Dismiss
            </button>
        </div>
    `).join('');
}

async function acknowledgeAlert(alertId) {
    try {
        await apiRequest(`/alerts/${alertId}/acknowledge`, 'POST');
        loadAlerts();
    } catch (error) {
        console.error('Failed to acknowledge alert:', error);
    }
}

async function dismissAllAlerts() {
    try {
        const result = await apiRequest('/alerts');
        const alerts = result.alerts;
        
        for (const alert of alerts) {
            await apiRequest(`/alerts/${alert.id}/acknowledge`, 'POST');
        }
        
        loadAlerts();
        showNotification('All alerts dismissed', 'success');
    } catch (error) {
        console.error('Failed to dismiss alerts:', error);
    }
}

// Statistics Functions
function updateStatistics(devices) {
    if (!devices) return;
    
    const total = devices.length;
    const up = devices.filter(d => d.current_status === 'UP').length;
    const down = devices.filter(d => d.current_status === 'DOWN').length;
    
    document.getElementById('totalDevices').textContent = total;
    document.getElementById('devicesUp').textContent = up;
    document.getElementById('devicesDown').textContent = down;
    document.getElementById('avgResponseTime').textContent = 'N/A';
}

// Auto Refresh
function startAutoRefresh(interval) {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
    
    autoRefreshInterval = setInterval(() => {
        loadDevices();
        loadAlerts();
    }, interval);
}

// Modal Functions
function showModal(modalId) {
    const modal = document.getElementById(modalId);
    modal.classList.add('show');
}

function hideModal(modalId) {
    const modal = document.getElementById(modalId);
    modal.classList.remove('show');
}

// Notification System
function showNotification(message, type = 'info', duration = 4000) {
    const container = document.getElementById('notificationContainer');
    if (!container) {
        console.log(`[${type.toUpperCase()}] ${message}`);
        return;
    }

    const notification = document.createElement('div');
    notification.className = `notification ${type}`;

    const textSpan = document.createElement('span');
    textSpan.innerHTML = escapeHtml(message);

    const closeBtn = document.createElement('button');
    closeBtn.setAttribute('type', 'button');
    closeBtn.innerHTML = '&times;';
    closeBtn.addEventListener('click', () => {
        if (container.contains(notification)) {
            container.removeChild(notification);
        }
    });

    notification.appendChild(textSpan);
    notification.appendChild(closeBtn);
    container.appendChild(notification);

    setTimeout(() => {
        if (container.contains(notification)) {
            container.removeChild(notification);
        }
    }, duration);
}

// Utility Functions
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text ? text.replace(/[&<>"']/g, m => map[m]) : '';
}

// Export functions for onclick handlers
window.acknowledgeAlert = acknowledgeAlert;

// Speed Test Functions
function setSpeedTestUI({ status, spinner, disableButtons }) {
    const statusElement = document.getElementById('speedTestStatus');
    const spinnerElement = document.getElementById('speedTestSpinner');
    const fullButton = document.getElementById('speedTestFull');
    const liteButton = document.getElementById('speedTestLite');

    if (statusElement) {
        statusElement.textContent = status;
    }

    if (spinnerElement) {
        spinnerElement.style.display = spinner ? 'block' : 'none';
    }

    [fullButton, liteButton].forEach((button) => {
        if (button) {
            button.disabled = disableButtons;
        }
    });
}

function renderSpeedTestResult(result) {
    if (!result) {
        return;
    }

    const resultsContainer = document.getElementById('speedTestResults');
    if (resultsContainer) {
        resultsContainer.style.display = 'grid';
    }

    const downloadElement = document.getElementById('downloadSpeed');
    const uploadElement = document.getElementById('uploadSpeed');
    const latencyElement = document.getElementById('latency');
    const serverElement = document.getElementById('speedServer');
    const timestampElement = document.getElementById('speedTimestamp');
    const toNumber = (value) => (typeof value === 'number' ? value : Number(value));

    if (downloadElement) {
        downloadElement.textContent = result.download_mbps !== null && result.download_mbps !== undefined
            ? toNumber(result.download_mbps).toFixed(2)
            : '-';
    }

    if (uploadElement) {
        uploadElement.textContent = result.upload_mbps !== null && result.upload_mbps !== undefined
            ? toNumber(result.upload_mbps).toFixed(2)
            : 'N/A';
    }

    if (latencyElement) {
        latencyElement.textContent = result.ping_ms !== null && result.ping_ms !== undefined
            ? toNumber(result.ping_ms).toFixed(2)
            : '-';
    }

    if (serverElement) {
        const server = result.server || {};
        const parts = [server.sponsor, server.name, server.country].filter(Boolean);
        serverElement.textContent = parts.length ? parts.join(' • ') : 'Unknown';
    }

    if (timestampElement && result.timestamp) {
        timestampElement.textContent = new Date(result.timestamp).toLocaleString();
    }
}

async function runSpeedTest(mode = 'full') {
    if (speedTestInProgress) {
        showNotification('A speed test is already in progress.', 'info', 3000);
        return;
    }

    speedTestInProgress = true;
    const runningMessage = mode === 'download-only'
        ? 'Running download-only speed test...'
        : 'Running full speed test (download + upload)...';

    setSpeedTestUI({ status: runningMessage, spinner: true, disableButtons: true });

    try {
        const response = await apiRequest('/network-speed', 'POST', { mode, force: true });
        const result = response.result || response;
        renderSpeedTestResult(result);
        setSpeedTestUI({ status: 'Speed test completed successfully.', spinner: false, disableButtons: false });
        showNotification('Network speed test completed.', 'success', 4000);
    } catch (error) {
        setSpeedTestUI({
            status: error?.message || 'Failed to run speed test. Please ensure the backend server is running.',
            spinner: false,
            disableButtons: false
        });
        console.error('Speed test failed:', error);
    } finally {
        speedTestInProgress = false;
    }
}
