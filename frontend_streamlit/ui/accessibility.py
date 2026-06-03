"""Accessibility and mobile responsiveness CSS enhancements."""

# CSS for mobile responsiveness, accessibility, and keyboard navigation
ACCESSIBILITY_CSS = """
/* Mobile Responsiveness */
@media (max-width: 768px) {
    .cos-runtime-bar {
        flex-direction: column;
        align-items: flex-start;
        padding: 12px;
    }
    
    .cos-runtime-icon {
        font-size: 1.2rem;
    }
    
    .cos-action-card {
        padding: 12px;
        margin-bottom: 8px;
    }
    
    .cos-insight-card {
        padding: 10px;
        margin-bottom: 6px;
    }
    
    .cos-button {
        width: 100%;
        padding: 12px;
        font-size: 0.9rem;
    }
    
    .cos-grid {
        grid-template-columns: 1fr;
    }
}

@media (max-width: 480px) {
    .cos-runtime-bar {
        font-size: 0.85rem;
    }
    
    .cos-badge {
        font-size: 0.6rem;
        padding: 2px 6px;
    }
}

/* Accessibility - Focus States */
*:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
}

.cos-button:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
    box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.2);
}

.cos-input:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
    box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.2);
}

/* Accessibility - High Contrast Mode */
@media (prefers-contrast: high) {
    .cos-runtime-bar {
        border: 2px solid #000;
    }
    
    .cos-action-card {
        border: 2px solid #000;
    }
    
    .cos-button {
        border: 2px solid #000;
    }
}

/* Accessibility - Reduced Motion */
@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }
}

/* Keyboard Navigation */
[tabindex="0"]:focus {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
}

.cos-card[tabindex="0"]:hover {
    background-color: #f3f4f6;
}

.cos-card[tabindex="0"]:focus {
    background-color: #eff6ff;
    outline: 2px solid #3b82f6;
}

/* Screen Reader Only Content */
.sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border-width: 0;
}

/* Skip to Main Content Link */
.skip-link {
    position: absolute;
    top: -40px;
    left: 0;
    background: #3b82f6;
    color: white;
    padding: 8px 16px;
    z-index: 100;
    transition: top 0.3s;
}

.skip-link:focus {
    top: 0;
}

/* Touch Targets for Mobile */
@media (hover: none) and (pointer: coarse) {
    .cos-button {
        min-height: 44px;
        min-width: 44px;
    }
    
    .cos-action-card {
        min-height: 44px;
    }
    
    .cos-insight-card {
        min-height: 44px;
    }
}

/* Text Scaling */
@media (max-width: 768px) {
    body {
        font-size: 16px;
    }
    
    h1 { font-size: 1.75rem; }
    h2 { font-size: 1.5rem; }
    h3 { font-size: 1.25rem; }
}

/* Color Accessibility - WCAG AA Compliant */
.cos-text-primary {
    color: #1f2937; /* Dark gray - passes WCAG AA */
}

.cos-text-secondary {
    color: #4b5563; /* Medium gray - passes WCAG AA */
}

.cos-text-muted {
    color: #6b7280; /* Light gray - passes WCAG AA on light backgrounds */
}

/* Link Accessibility */
a {
    color: #2563eb;
    text-decoration: underline;
}

a:hover {
    color: #1d4ed8;
    text-decoration: none;
}

a:focus-visible {
    outline: 2px solid #2563eb;
    outline-offset: 2px;
    background-color: #eff6ff;
}

/* Form Accessibility */
label {
    font-weight: 500;
    margin-bottom: 4px;
    display: block;
}

input[type="text"],
input[type="email"],
input[type="number"],
textarea,
select {
    padding: 8px 12px;
    border: 1px solid #d1d5db;
    border-radius: 4px;
    font-size: 1rem;
    min-height: 44px;
}

input:focus,
textarea:focus,
select:focus {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
    border-color: #3b82f6;
}

/* Error States */
.cos-error {
    color: #dc2626;
    font-weight: 500;
}

.cos-error-border {
    border-color: #dc2626 !important;
}

/* Success States */
.cos-success {
    color: #059669;
    font-weight: 500;
}

/* Warning States */
.cos-warning {
    color: #d97706;
    font-weight: 500;
}

/* Loading States */
.cos-loading {
    opacity: 0.6;
    pointer-events: none;
}

/* Responsive Grid */
.cos-responsive-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 16px;
}

@media (max-width: 640px) {
    .cos-responsive-grid {
        grid-template-columns: 1fr;
        gap: 12px;
    }
}

/* Responsive Tables */
@media (max-width: 768px) {
    .cos-table-wrapper {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
    }
    
    .cos-table {
        min-width: 600px;
    }
}

/* Dark Mode Support */
@media (prefers-color-scheme: dark) {
    .cos-text-primary {
        color: #f9fafb;
    }
    
    .cos-text-secondary {
        color: #d1d5db;
    }
    
    .cos-text-muted {
        color: #9ca3af;
    }
    
    .cos-card {
        background-color: #1f2937;
        border-color: #374151;
    }
}
"""


def inject_accessibility_css() -> str:
    """Inject accessibility and responsive CSS into Streamlit."""
    return f"<style>{ACCESSIBILITY_CSS}</style>"


def render_skip_link() -> str:
    """Render a skip to main content link for keyboard users."""
    return """
    <a href="#main-content" class="skip-link">Skip to main content</a>
    <style>
    .skip-link {{
        position: absolute;
        top: -40px;
        left: 0;
        background: #3b82f6;
        color: white;
        padding: 8px 16px;
        z-index: 100;
        transition: top 0.3s;
        text-decoration: none;
    }}
    .skip-link:focus {{
        top: 0;
    }}
    </style>
    """


def render_aria_label(element_id: str, label: str) -> str:
    """Render an ARIA label for screen readers."""
    return f'aria-label="{label}" id="{element_id}"'


def render_aria_live(region_id: str, polite: bool = True) -> str:
    """Render an ARIA live region for dynamic content updates."""
    return f'aria-live="{"polite" if polite else "assertive"}" id="{region_id}"'


def render_keyboard_hint(hint: str) -> str:
    """Render a keyboard navigation hint."""
    return f"""
    <span class="sr-only">Press</span>
    <kbd style="
        background: #f3f4f6;
        border: 1px solid #d1d5db;
        border-radius: 4px;
        padding: 2px 6px;
        font-family: monospace;
        font-size: 0.85rem;
        color: #374151;
    ">{hint}</kbd>
    <span class="sr-only">to activate</span>
    """
