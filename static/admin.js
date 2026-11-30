// Admin Dashboard Logic

const views = {
    dashboard: `
        <div class="admin-header">
            <h2>Dashboard Overview</h2>
            <button class="action-btn" onclick="refreshStats()"><i data-lucide="refresh-cw"></i> Refresh</button>
        </div>
        
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-icon"><i data-lucide="users"></i></div>
                <div class="stat-info">
                    <h3 id="totalUsers">-</h3>
                    <p>Total Users</p>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon"><i data-lucide="message-square"></i></div>
                <div class="stat-info">
                    <h3 id="totalChats">-</h3>
                    <p>Total Chats</p>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon"><i data-lucide="activity"></i></div>
                <div class="stat-info">
                    <h3 id="activeNow">-</h3>
                    <p>Active Now</p>
                </div>
            </div>
        </div>
        
        <div class="chart-wrapper">
            <canvas id="usageChart"></canvas>
        </div>
        
        <h3>Recent Activity</h3>
        <table class="data-table">
            <thead>
                <tr>
                    <th>User</th>
                    <th>Action</th>
                    <th>Time</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody id="activityTable">
                <!-- Data -->
            </tbody>
        </table>
    `,
    users: `
        <div class="admin-header">
            <h2>User Management</h2>
            <input type="text" placeholder="Search users..." style="padding: 10px; border-radius: 8px; border: none;">
        </div>
        <table class="data-table">
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Location</th>
                    <th>Joined</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody id="usersTable">
                <!-- Data -->
            </tbody>
        </table>
    `,
    analytics: `<h2>Analytics (Coming Soon)</h2>`,
    settings: `<h2>Settings (Coming Soon)</h2>`
};
let usageChartInstance = null;

function init() {
    lucide.createIcons();
    switchView('dashboard');
}

window.switchView = (viewName, evt = null) => {
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
    const navTarget = evt?.currentTarget || document.querySelector(`.nav-item[data-view="${viewName}"]`);
    if (navTarget) navTarget.classList.add('active');
    
    const content = document.getElementById('mainContent');
    content.innerHTML = views[viewName] || views.dashboard;
    lucide.createIcons();
    
    if (viewName === 'dashboard') {
        loadDashboardData();
    } else if (viewName === 'users') {
        loadUsers();
    }
};

window.refreshStats = () => {
    loadDashboardData();
};

async function loadDashboardData() {
    try {
        const res = await fetch('/api/admin/stats');
        const data = await res.json();
        
        document.getElementById('totalUsers').textContent = data.total_users;
        document.getElementById('totalChats').textContent = data.api_calls_today;
        document.getElementById('activeNow').textContent = data.active_now;
        
        // Render Chart
        const ctx = document.getElementById('usageChart').getContext('2d');
        if (usageChartInstance) {
            usageChartInstance.destroy();
        }
        usageChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                datasets: [{
                    label: 'API Calls',
                    data: [12, 19, 3, 5, 2, 3, 10], // Mock data
                    borderColor: '#ffd700',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: 'white' } }
                },
                scales: {
                    y: { ticks: { color: 'rgba(255,255,255,0.7)' }, grid: { color: 'rgba(255,255,255,0.1)' } },
                    x: { ticks: { color: 'rgba(255,255,255,0.7)' }, grid: { color: 'rgba(255,255,255,0.1)' } }
                }
            }
        });
        
    } catch (err) {
        console.error("Failed to load stats", err);
    }
}

async function loadUsers() {
    // Mock users for now
    const users = [
        { id: '1', name: 'Gaurav', location: 'Mumbai', joined: '2025-11-20' },
        { id: '2', name: 'Test User', location: 'Delhi', joined: '2025-11-21' }
    ];
    
    const tbody = document.getElementById('usersTable');
    tbody.innerHTML = users.map(u => `
        <tr>
            <td>${u.id}</td>
            <td>${u.name}</td>
            <td>${u.location}</td>
            <td>${u.joined}</td>
            <td><button>Edit</button></td>
        </tr>
    `).join('');
}

init();
