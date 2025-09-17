// map.js
// Generic map behaviors for map view and navigation view.
// Expects SLOTS_DATA global for map view; NAV_TARGET for navigation.

function initMapView() {
    const slots = window.SLOTS_DATA || [];
    const map = L.map('map').setView([28.6139, 77.2090], 15);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: 'Map data © OpenStreetMap contributors'
    }).addTo(map);

    // prepare markers array to compute nearest
    const markers = [];

    slots.forEach(s => {
        const lat = parseFloat(s.latitude);
        const lng = parseFloat(s.longitude);
        const free = !s.is_occupied;
        // Choose style: EV (blue), else green/red
        const color = s.ev_available ? 'blue' : (free ? 'green' : 'red');
        const circle = L.circleMarker([lat, lng], {
            radius: 10,
            color: color,
            fillColor: color,
            fillOpacity: 0.9
        }).addTo(map);

        const popupHtml = `<b>Slot: ${s.slot_number}</b><br>Status: ${s.is_occupied ? 'Occupied 🔴' : 'Free 🟢'}<br>
            EV: ${s.ev_available ? 'Yes 🔌' : 'No'}<br>
            <a href="/book/${s.id}">Book This Slot</a>`;
        circle.bindPopup(popupHtml);
        markers.push({slot: s, marker: circle});
    });

    // nearest button
    const nearestBtn = document.getElementById('nearestBtn');
    if (nearestBtn) {
        nearestBtn.addEventListener('click', () => {
            if (!navigator.geolocation) {
                alert('Geolocation not available in your browser. Showing first available slot.');
                const candidate = markers.find(m => !m.slot.is_occupied);
                if (candidate) {
                    map.setView([candidate.slot.latitude, candidate.slot.longitude], 17);
                    candidate.marker.openPopup();
                } else {
                    alert('No free slots at the moment.');
                }
                return;
            }
            navigator.geolocation.getCurrentPosition(pos => {
                const ux = pos.coords.latitude;
                const uy = pos.coords.longitude;
                // compute nearest free slot (Euclidean approx)
                let best = null;
                let bestDist = Infinity;
                markers.forEach(m => {
                    if (m.slot.is_occupied) return;
                    const dx = ux - parseFloat(m.slot.latitude);
                    const dy = uy - parseFloat(m.slot.longitude);
                    const d = Math.sqrt(dx*dx + dy*dy);
                    if (d < bestDist) { bestDist = d; best = m; }
                });
                if (best) {
                    map.setView([best.slot.latitude, best.slot.longitude], 17);
                    best.marker.openPopup();
                } else {
                    alert('No free slots available right now.');
                }
            }, err => {
                alert('Could not get your location. Showing first available slot.');
                const candidate = markers.find(m => !m.slot.is_occupied);
                if (candidate) {
                    map.setView([candidate.slot.latitude, candidate.slot.longitude], 17);
                    candidate.marker.openPopup();
                }
            }, {timeout:5000});
        });
    }
}

function initNavigationView() {
    // NAV_TARGET present when showing navigation page
    const target = window.NAV_TARGET;
    if (!target) return;
    const map = L.map('navmap').setView([target.lat, target.lng], 16);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);

    // Ask for user location and draw a line from user -> target
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(pos => {
            const ulat = pos.coords.latitude;
            const ulng = pos.coords.longitude;
            const userMarker = L.marker([ulat, ulng]).addTo(map).bindPopup('You are here').openPopup();
            const targetMarker = L.marker([target.lat, target.lng]).addTo(map).bindPopup(`Slot: ${target.slot_number}`);
            // draw a direct polyline as mock route
            const route = L.polyline([[ulat, ulng], [target.lat, target.lng]], {weight: 4, dashArray: '6 6'}).addTo(map);
            map.fitBounds(route.getBounds().pad(0.4));
        }, err => {
            // fallback: only show target
            L.marker([target.lat, target.lng]).addTo(map).bindPopup(`Slot: ${target.slot_number}`).openPopup();
        }, {timeout:5000});
    } else {
        L.marker([target.lat, target.lng]).addTo(map).bindPopup(`Slot: ${target.slot_number}`).openPopup();
    }
}

// Auto-detect which map to init
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('map')) {
        initMapView();
    }
    if (document.getElementById('navmap')) {
        initNavigationView();
    }
});
