"""
GPS Dashboard — OpenFaaS Function Handler
==========================================
Serves an interactive web dashboard with a Leaflet.js map
that displays the user's GPS location by calling the gps-locator function.

Author: 2022BCS0168
Course: CSS421 — Edge Computing
"""

import json


DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GPS Location Dashboard — OpenFaaS</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
            color: #e0e0e0;
            min-height: 100vh;
            overflow-x: hidden;
        }

        .header {
            text-align: center;
            padding: 24px 20px 16px;
            background: rgba(255,255,255,0.03);
            backdrop-filter: blur(20px);
            border-bottom: 1px solid rgba(255,255,255,0.06);
        }

        .header h1 {
            font-size: 1.6rem;
            font-weight: 700;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 4px;
        }

        .header p {
            font-size: 0.8rem;
            color: #888;
            font-weight: 300;
        }

        .header .badge {
            display: inline-block;
            margin-top: 6px;
            padding: 3px 10px;
            border-radius: 20px;
            font-size: 0.65rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        .badge-live {
            background: rgba(76, 175, 80, 0.15);
            color: #4caf50;
            border: 1px solid rgba(76, 175, 80, 0.3);
        }

        .badge-loading {
            background: rgba(255, 193, 7, 0.15);
            color: #ffc107;
            border: 1px solid rgba(255, 193, 7, 0.3);
        }

        .badge-error {
            background: rgba(244, 67, 54, 0.15);
            color: #f44336;
            border: 1px solid rgba(244, 67, 54, 0.3);
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            display: grid;
            grid-template-columns: 1fr 360px;
            gap: 20px;
            min-height: calc(100vh - 100px);
        }

        @media (max-width: 900px) {
            .container {
                grid-template-columns: 1fr;
            }
        }

        .card {
            background: rgba(255, 255, 255, 0.04);
            backdrop-filter: blur(24px);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 16px;
            overflow: hidden;
            transition: all 0.3s ease;
        }

        .card:hover {
            border-color: rgba(102, 126, 234, 0.25);
            box-shadow: 0 8px 32px rgba(102, 126, 234, 0.1);
        }

        .card-header {
            padding: 16px 20px 12px;
            border-bottom: 1px solid rgba(255,255,255,0.06);
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .card-header .icon {
            width: 32px;
            height: 32px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1rem;
        }

        .card-header .icon-map { background: rgba(102, 126, 234, 0.15); }
        .card-header .icon-loc { background: rgba(118, 75, 162, 0.15); }
        .card-header .icon-net { background: rgba(76, 175, 80, 0.15); }
        .card-header .icon-svc { background: rgba(255, 152, 0, 0.15); }

        .card-header h2 {
            font-size: 0.9rem;
            font-weight: 600;
            color: #ccc;
        }

        #map {
            height: 100%;
            min-height: 500px;
            border-radius: 0 0 16px 16px;
        }

        .sidebar {
            display: flex;
            flex-direction: column;
            gap: 16px;
        }

        .info-grid {
            padding: 16px 20px;
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
        }

        .info-item {
            background: rgba(255,255,255,0.03);
            border-radius: 10px;
            padding: 10px 12px;
            transition: background 0.2s;
        }

        .info-item:hover {
            background: rgba(255,255,255,0.06);
        }

        .info-item.full-width {
            grid-column: 1 / -1;
        }

        .info-label {
            font-size: 0.6rem;
            text-transform: uppercase;
            letter-spacing: 1.2px;
            color: #777;
            margin-bottom: 4px;
            font-weight: 500;
        }

        .info-value {
            font-size: 0.85rem;
            font-weight: 500;
            color: #ddd;
            word-break: break-all;
        }

        .info-value.highlight {
            color: #667eea;
            font-weight: 600;
        }

        .maps-link {
            display: block;
            margin: 0 20px 16px;
            padding: 10px;
            text-align: center;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            text-decoration: none;
            border-radius: 10px;
            font-size: 0.8rem;
            font-weight: 600;
            transition: all 0.3s;
            letter-spacing: 0.5px;
        }

        .maps-link:hover {
            transform: translateY(-1px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.35);
        }

        .loading-spinner {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 40px;
            color: #888;
        }

        .spinner {
            width: 32px;
            height: 32px;
            border: 3px solid rgba(102, 126, 234, 0.2);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
            margin-bottom: 12px;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        .footer {
            text-align: center;
            padding: 16px;
            font-size: 0.65rem;
            color: #555;
        }

        .footer a {
            color: #667eea;
            text-decoration: none;
        }

        /* Leaflet dark theme overrides */
        .leaflet-container {
            background: #1a1a2e;
        }

        .leaflet-popup-content-wrapper {
            background: rgba(30, 30, 50, 0.95);
            backdrop-filter: blur(12px);
            color: #ddd;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.1);
            box-shadow: 0 8px 32px rgba(0,0,0,0.4);
        }

        .leaflet-popup-tip {
            background: rgba(30, 30, 50, 0.95);
        }

        .leaflet-popup-content {
            margin: 12px 16px;
            font-family: 'Inter', sans-serif;
            font-size: 0.8rem;
            line-height: 1.5;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>📍 GPS Location Dashboard</h1>
        <p>OpenFaaS Microservice — Edge Computing Assignment</p>
        <span id="statusBadge" class="badge badge-loading">⏳ Loading…</span>
    </div>

    <div class="container">
        <div class="card">
            <div class="card-header">
                <div class="icon icon-map">🗺️</div>
                <h2>Live Map</h2>
            </div>
            <div id="map"></div>
        </div>

        <div class="sidebar">
            <!-- Location Card -->
            <div class="card">
                <div class="card-header">
                    <div class="icon icon-loc">📍</div>
                    <h2>Location Details</h2>
                </div>
                <div id="locationInfo" class="info-grid">
                    <div class="loading-spinner">
                        <div class="spinner"></div>
                        <span>Detecting location…</span>
                    </div>
                </div>
            </div>

            <!-- Network Card -->
            <div class="card">
                <div class="card-header">
                    <div class="icon icon-net">🌐</div>
                    <h2>Network Info</h2>
                </div>
                <div id="networkInfo" class="info-grid">
                    <div class="loading-spinner">
                        <div class="spinner"></div>
                        <span>Resolving…</span>
                    </div>
                </div>
            </div>

            <!-- Service Card -->
            <div class="card">
                <div class="card-header">
                    <div class="icon icon-svc">⚙️</div>
                    <h2>Service Metadata</h2>
                </div>
                <div id="serviceInfo" class="info-grid">
                    <div class="loading-spinner">
                        <div class="spinner"></div>
                        <span>Connecting…</span>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <div class="footer">
        Powered by <a href="https://www.openfaas.com">OpenFaaS</a> •
        CSS421 Edge Computing Assignment •
        IIIT Kottayam
    </div>

    <script>
        // Initialize dark-themed map
        const map = L.map('map').setView([20.5937, 78.9629], 5);

        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 19
        }).addTo(map);

        // Custom marker icon
        const markerIcon = L.divIcon({
            html: '<div style="width:20px;height:20px;background:linear-gradient(135deg,#667eea,#764ba2);border-radius:50%;border:3px solid #fff;box-shadow:0 0 16px rgba(102,126,234,0.6),0 0 40px rgba(102,126,234,0.3);"></div>',
            className: '',
            iconSize: [20, 20],
            iconAnchor: [10, 10],
            popupAnchor: [0, -14]
        });

        // Determine the gateway URL — same origin as this page
        const gatewayBase = window.location.origin;
        const apiUrl = `${gatewayBase}/function/gps-locator`;

        async function fetchLocation() {
            try {
                const resp = await fetch(apiUrl);
                const data = await resp.json();

                if (data.status === 'success') {
                    renderLocation(data);
                    document.getElementById('statusBadge').textContent = '🟢 Live';
                    document.getElementById('statusBadge').className = 'badge badge-live';
                } else {
                    showError(data.message || 'Unknown error');
                }
            } catch (err) {
                showError('Failed to connect to gps-locator: ' + err.message);
            }
        }

        function renderLocation(data) {
            const loc = data.location;
            const net = data.network;
            const svc = data.service;

            // Center map on location
            map.setView([loc.latitude, loc.longitude], 13);

            // Add marker
            const marker = L.marker([loc.latitude, loc.longitude], { icon: markerIcon }).addTo(map);
            marker.bindPopup(
                `<strong>${loc.city}, ${loc.region}</strong><br>` +
                `${loc.country} (${loc.country_code})<br>` +
                `<small>${loc.latitude.toFixed(4)}, ${loc.longitude.toFixed(4)}</small>`
            ).openPopup();

            // Add accuracy circle
            L.circle([loc.latitude, loc.longitude], {
                radius: 2000,
                color: '#667eea',
                fillColor: '#667eea',
                fillOpacity: 0.08,
                weight: 1.5,
                dashArray: '6 4'
            }).addTo(map);

            // Location details
            document.getElementById('locationInfo').innerHTML = `
                <div class="info-item">
                    <div class="info-label">Latitude</div>
                    <div class="info-value highlight">${loc.latitude.toFixed(6)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Longitude</div>
                    <div class="info-value highlight">${loc.longitude.toFixed(6)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">City</div>
                    <div class="info-value">${loc.city}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Region</div>
                    <div class="info-value">${loc.region}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Country</div>
                    <div class="info-value">${loc.country} (${loc.country_code})</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Timezone</div>
                    <div class="info-value">${loc.timezone}</div>
                </div>
                <div class="info-item full-width">
                    <div class="info-label">Zip Code</div>
                    <div class="info-value">${loc.zip_code || 'N/A'}</div>
                </div>
            `;

            // Add maps link
            const linkContainer = document.createElement('div');
            linkContainer.innerHTML = '<a class="maps-link" href="' + data.maps_url + '" target="_blank" rel="noopener">🗺️ Open in Google Maps ↗</a>';
            document.getElementById('locationInfo').parentElement.appendChild(linkContainer.firstChild);

            // Network details
            document.getElementById('networkInfo').innerHTML = `
                <div class="info-item full-width">
                    <div class="info-label">IP Address</div>
                    <div class="info-value highlight">${data.ip_address}</div>
                </div>
                <div class="info-item full-width">
                    <div class="info-label">ISP</div>
                    <div class="info-value">${net.isp}</div>
                </div>
                <div class="info-item full-width">
                    <div class="info-label">Organization</div>
                    <div class="info-value">${net.organization}</div>
                </div>
                <div class="info-item full-width">
                    <div class="info-label">AS Number</div>
                    <div class="info-value">${net.as_number}</div>
                </div>
            `;

            // Service metadata
            document.getElementById('serviceInfo').innerHTML = `
                <div class="info-item">
                    <div class="info-label">Service</div>
                    <div class="info-value">${svc.name}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Version</div>
                    <div class="info-value">${svc.version}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Platform</div>
                    <div class="info-value">${svc.platform}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Timestamp</div>
                    <div class="info-value">${new Date(data.timestamp).toLocaleString()}</div>
                </div>
            `;
        }

        function showError(msg) {
            document.getElementById('statusBadge').textContent = '🔴 Error';
            document.getElementById('statusBadge').className = 'badge badge-error';
            document.getElementById('locationInfo').innerHTML =
                '<div class="info-item full-width"><div class="info-label">Error</div><div class="info-value" style="color:#f44336">' + msg + '</div></div>';
            document.getElementById('networkInfo').innerHTML = '';
            document.getElementById('serviceInfo').innerHTML = '';
        }

        // Fetch on load
        fetchLocation();

        // Auto-refresh every 60 seconds
        setInterval(fetchLocation, 60000);
    </script>
</body>
</html>"""


def handle(event, context):
    """
    Serve the GPS dashboard HTML page.
    """
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "text/html; charset=utf-8",
            "Cache-Control": "no-cache",
        },
        "body": DASHBOARD_HTML,
    }
