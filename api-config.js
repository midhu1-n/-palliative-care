/**
 * API Configuration Helper
 * Detects the environment and provides the correct API base URL
 * Works in both browser (localhost) and Capacitor mobile app
 */

function getApiBaseUrl() {
    // Check if running in Capacitor (mobile app)
    if (window.Capacitor) {
        // Use the server URL from localStorage (set on launcher page)
        // Or default to Android emulator address
        const savedUrl = localStorage.getItem('server_url');
        if (savedUrl) {
            return `${savedUrl}/api`;
        }
        // Default for physical device testing
        return 'http://172.30.103.157:8000/api';
    }

    // Running in browser - use dynamic origin so it works regardless of network IP changes
    return window.location.origin + '/api';
}

// Global API_BASE constant
const API_BASE = getApiBaseUrl();

console.log('API Base URL:', API_BASE);

// Universal Mobile Back Button & Hardware Back Handling
document.addEventListener('DOMContentLoaded', () => {
    const isMobile = window.innerWidth <= 768 || !!window.Capacitor;
    const path = window.location.pathname;
    const isDashboardOrLogin = path.endsWith('dashboard_v4.html') ||
        path.endsWith('doctor_dashboard.html') ||
        path.endsWith('assigned_doctor_dashboard.html') ||
        path.endsWith('index.html') ||
        path.endsWith('/') ||
        path.includes('login');

    // 1. Hardware Back Button (Capacitor)
    if (window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.App) {
        window.Capacitor.Plugins.App.addListener('backButton', () => {
            if (isDashboardOrLogin) {
                window.Capacitor.Plugins.App.exitApp();
            } else {
                window.history.back();
            }
        });
    }

    // 2. UI Back Button injection
    if (isMobile && !isDashboardOrLogin) {
        // Only inject if there isn't one already
        if (!document.getElementById('mobile-ui-back-btn')) {
            const btn = document.createElement('div');
            btn.id = 'mobile-ui-back-btn';
            btn.innerHTML = '<i class="fas fa-arrow-left"></i>';
            btn.style.position = 'fixed';
            btn.style.top = 'max(15px, env(safe-area-inset-top))';
            btn.style.left = '15px';
            btn.style.zIndex = '10000';
            btn.style.background = 'white';
            btn.style.color = '#334155';
            btn.style.borderRadius = '50%';
            btn.style.width = '40px';
            btn.style.height = '40px';
            btn.style.boxShadow = '0 2px 10px rgba(0,0,0,0.1)';
            btn.style.cursor = 'pointer';
            btn.style.display = 'flex';
            btn.style.alignItems = 'center';
            btn.style.justifyContent = 'center';

            btn.onclick = () => window.history.back();

            document.body.appendChild(btn);

            // Add top padding to the main container so content isn't hidden behind the back button
            const main = document.querySelector('.main');
            if (main) {
                main.style.paddingTop = '60px';
            }
        }
    }

    // 3. Dynamic Bottom Navigation Home Links & Role-Based Hiding
    const userRole = localStorage.getItem('user_role');
    const bottomNavLinks = document.querySelectorAll('.bottom-nav a');
    const sidebarLinks = document.querySelectorAll('.sidebar a');

    // Handle Mobile Home Routing & Global Bottom Nav Hiding
    bottomNavLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (!href) return;

        // Mobile Home Routing
        if (isMobile && (href.includes('dashboard_v4.html') || href.includes('assigned_doctor_dashboard.html') || href.includes('doctor_dashboard.html') || href.startsWith('dashboard.html'))) {
            if (userRole === 'head_nurse') {
                link.setAttribute('href', 'mobile_dashboard_v4.html');
            } else if (userRole === 'assigned_doctor') {
                link.setAttribute('href', 'mobile_assigned_doctor_dashboard.html');
            } else if (userRole === 'doctor') {
                link.setAttribute('href', 'doctor_dashboard.html');
            }
        }

        // Hide Head Nurse specific links from doctors
        if (userRole && userRole !== 'head_nurse') {
            const unauthorizedPaths = ['visits', 'map', 'gis', 'equipment', 'analytics', 'voice', 'reports'];
            const isUnauthorized = unauthorizedPaths.some(path => href.includes(path));
            if (isUnauthorized) {
                link.style.display = 'none';
            }
        }
    });

    // Handle Sidebar Hiding
    if (userRole && userRole !== 'head_nurse') {
        sidebarLinks.forEach(link => {
            const href = link.getAttribute('href');
            if (!href) return;
            const unauthorizedPaths = ['visits', 'map', 'gis', 'equipment', 'analytics', 'voice', 'reports'];
            if (unauthorizedPaths.some(path => href.includes(path))) {
                link.style.display = 'none';
            }
        });
    }
});
