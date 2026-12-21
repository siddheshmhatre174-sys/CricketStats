// IPL Data Analysis Platform - Main JavaScript

// Global application state
const IPLApp = {
    charts: {},
    data: {},
    initialized: false
};

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

// Main initialization function
function initializeApp() {
    if (IPLApp.initialized) return;
    
    // Initialize tooltips
    initializeTooltips();
    
    // Initialize file upload handlers
    initializeFileUpload();
    
    // Initialize responsive charts
    initializeResponsiveCharts();
    
    // Initialize navigation
    initializeNavigation();
    
    IPLApp.initialized = true;
    console.log('IPL Analytics Platform initialized');
}

// Initialize Bootstrap tooltips
function initializeTooltips() {
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    const tooltipList = [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
}

// File upload functionality
function initializeFileUpload() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    
    fileInputs.forEach(input => {
        input.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                validateCSVFile(file, input);
            }
        });
    });
}

// Validate CSV files
function validateCSVFile(file, input) {
    // Check file type
    if (!file.name.toLowerCase().endsWith('.csv')) {
        showAlert('Please select a CSV file', 'error');
        input.value = '';
        return false;
    }
    
    // Check file size (max 50MB)
    const maxSize = 50 * 1024 * 1024; // 50MB
    if (file.size > maxSize) {
        showAlert('File size must be less than 50MB', 'error');
        input.value = '';
        return false;
    }
    
    // Visual feedback
    const label = input.closest('.form-group')?.querySelector('label') || 
                  input.parentElement.querySelector('label');
    if (label) {
        label.style.color = 'var(--bs-success)';
        setTimeout(() => {
            label.style.color = '';
        }, 2000);
    }
    
    return true;
}

// Show alert messages
function showAlert(message, type = 'info') {
    const alertContainer = document.querySelector('.container') || document.body;
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
    const icon = document.createElement('i');
    icon.className = `fas fa-${type === 'error' ? 'exclamation-triangle' : 'info-circle'} me-2`;
    const messageNode = document.createElement('span');
    messageNode.textContent = message;
    const closeButton = document.createElement('button');
    closeButton.type = 'button';
    closeButton.className = 'btn-close';
    closeButton.setAttribute('data-bs-dismiss', 'alert');
    closeButton.setAttribute('aria-label', 'Close');
    alertDiv.append(icon, messageNode, closeButton);
    
    alertContainer.insertBefore(alertDiv, alertContainer.firstChild);
    
    // Auto dismiss after 5 seconds
    setTimeout(() => {
        if (alertDiv && alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

// Responsive chart handling
function initializeResponsiveCharts() {
    // Make Plotly charts responsive
    window.addEventListener('resize', debounce(() => {
        Object.keys(IPLApp.charts).forEach(chartId => {
            if (document.getElementById(chartId)) {
                Plotly.Plots.resize(chartId);
            }
        });
    }, 250));
}

// Navigation enhancements
function initializeNavigation() {
    // Highlight active navigation item
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
    
    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// Utility function: Debounce
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Loading state management
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<div class="loading"></div>';
        element.classList.add('loading');
    }
}

function hideLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.classList.remove('loading');
    }
}

// Chart utilities
function createChart(elementId, data, layout, config = {}) {
    return new Promise((resolve, reject) => {
        try {
            const defaultConfig = {
                responsive: true,
                displayModeBar: true,
                displaylogo: false,
                modeBarButtonsToRemove: ['pan2d', 'lasso2d', 'select2d']
            };
            
            const finalConfig = { ...defaultConfig, ...config };
            
            Plotly.newPlot(elementId, data, layout, finalConfig)
                .then(() => {
                    IPLApp.charts[elementId] = true;
                    resolve();
                })
                .catch(reject);
        } catch (error) {
            reject(error);
        }
    });
}

// API request utility
async function apiRequest(url, options = {}) {
    try {
        showLoading('loadingIndicator');
        
        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            }
        };
        
        const finalOptions = { ...defaultOptions, ...options };
        const response = await fetch(url, finalOptions);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API request failed:', error);
        showAlert(`Request failed: ${error.message}`, 'error');
        throw error;
    } finally {
        hideLoading('loadingIndicator');
    }
}

// Table utilities
function sortTable(tableId, columnIndex, dataType = 'string') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    rows.sort((a, b) => {
        const aVal = a.cells[columnIndex].textContent.trim();
        const bVal = b.cells[columnIndex].textContent.trim();
        
        if (dataType === 'number') {
            return parseFloat(aVal) - parseFloat(bVal);
        } else {
            return aVal.localeCompare(bVal);
        }
    });
    
    // Re-append sorted rows
    rows.forEach(row => tbody.appendChild(row));
}

// Data formatting utilities
function formatNumber(num, decimals = 0) {
    if (isNaN(num)) return '-';
    return Number(num).toLocaleString(undefined, {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    });
}

function formatPercentage(num, decimals = 1) {
    if (isNaN(num)) return '-';
    return `${Number(num).toFixed(decimals)}%`;
}

// Export functions for use in templates
window.IPLApp = IPLApp;
window.showAlert = showAlert;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
window.createChart = createChart;
window.apiRequest = apiRequest;
window.sortTable = sortTable;
window.formatNumber = formatNumber;
window.formatPercentage = formatPercentage;

// Performance monitoring
if (window.performance && window.performance.mark) {
    window.performance.mark('ipl-app-start');
    
    window.addEventListener('load', () => {
        window.performance.mark('ipl-app-end');
        window.performance.measure('ipl-app-load', 'ipl-app-start', 'ipl-app-end');
        
        const measure = window.performance.getEntriesByName('ipl-app-load')[0];
        console.log(`IPL App loaded in ${measure.duration.toFixed(2)}ms`);
    });
}

// Service Worker registration (if available)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        // Service worker can be added later for offline functionality
        console.log('Service Worker support detected');
    });
}

// Handle online/offline status
window.addEventListener('online', () => {
    showAlert('Connection restored', 'success');
});

window.addEventListener('offline', () => {
    showAlert('You are now offline. Some features may not be available.', 'warning');
});

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + K for quick search (can be implemented later)
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        // Focus search input if it exists
        const searchInput = document.querySelector('input[type="search"]');
        if (searchInput) {
            searchInput.focus();
        }
    }
});

// Print functionality
function printPage() {
    window.print();
}

// Export data functionality (placeholder for future implementation)
function exportData(format = 'csv') {
    showAlert(`Export functionality for ${format.toUpperCase()} will be available soon`, 'info');
}

// Make utility functions globally available
window.printPage = printPage;
window.exportData = exportData;

console.log('IPL Analytics Platform JavaScript loaded successfully');
