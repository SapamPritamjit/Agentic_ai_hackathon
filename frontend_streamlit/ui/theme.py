"""CampusOS — glassmorphism + neon futuristic theme."""

import streamlit as st


def inject_theme() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
  font-family: 'Inter', system-ui, sans-serif;
}

.stApp {
  background: radial-gradient(ellipse 120% 80% at 50% -20%, #1e1b4b 0%, transparent 50%),
              radial-gradient(ellipse 80% 50% at 100% 50%, rgba(109,40,217,0.15) 0%, transparent 50%),
              linear-gradient(180deg, #070b14 0%, #0f172a 45%, #0b0f17 100%);
  color: #e2e8f0;
}

.block-container {
  padding-top: 1rem;
  max-width: 1280px;
  overflow-x: hidden;
}

/* Prevent text clipping in metrics and cards */
.cos-wrap-text,
.cos-wrap-text * {
  overflow-wrap: break-word;
  word-break: break-word;
  white-space: normal !important;
}

[data-testid="stMetric"] label,
[data-testid="stMetric"] [data-testid="stMetricValue"],
[data-testid="stMetric"] [data-testid="stMetricLabel"] {
  overflow-wrap: break-word;
  word-break: break-word;
  white-space: normal !important;
}

[data-testid="stMetricValue"] {
  font-size: 1.05rem !important;
  line-height: 1.35 !important;
}

.cos-metric-card {
  background: rgba(15, 23, 42, 0.55);
  border: 1px solid rgba(148, 163, 184, 0.12);
  border-radius: 12px;
  padding: 0.65rem 0.75rem;
  margin-bottom: 0.35rem;
  min-width: 0;
}

.cos-metric-card .cos-metric-label {
  font-size: 0.78rem;
  color: #94a3b8;
  margin-bottom: 0.25rem;
}

.cos-metric-card .cos-metric-value {
  font-size: 1.05rem;
  font-weight: 600;
  color: #e2e8f0;
  line-height: 1.35;
}

.cos-section-gap { margin-bottom: 1.25rem; }

/* Government application flow timeline */
.cos-flow-wrap { margin: 0.5rem 0 1rem 0; }
.cos-flow-step {
  display: flex;
  gap: 0.85rem;
  margin-bottom: 0.9rem;
  padding: 0.85rem 1rem;
  background: rgba(15, 23, 42, 0.65);
  border: 1px solid rgba(148, 163, 184, 0.15);
  border-radius: 14px;
  min-width: 0;
}
.cos-flow-step.done {
  border-color: rgba(52, 211, 153, 0.45);
  box-shadow: 0 0 12px rgba(16, 185, 129, 0.12);
}
.cos-flow-step.active {
  border-color: rgba(167, 139, 250, 0.5);
  box-shadow: 0 0 16px rgba(109, 40, 217, 0.18);
}
.cos-flow-badge {
  flex-shrink: 0;
  width: 2.1rem;
  height: 2.1rem;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.9rem;
  background: linear-gradient(135deg, #6d28d9, #2563eb);
  color: #fff;
  box-shadow: 0 0 14px rgba(109, 40, 217, 0.35);
}
.cos-flow-step.done .cos-flow-badge {
  background: linear-gradient(135deg, #059669, #10b981);
}
.cos-flow-body { flex: 1; min-width: 0; }
.cos-flow-title {
  font-weight: 600;
  color: #e2e8f0;
  margin-bottom: 0.25rem;
  overflow-wrap: break-word;
  word-break: break-word;
}
.cos-flow-desc {
  color: #94a3b8;
  font-size: 0.88rem;
  margin-bottom: 0.35rem;
  overflow-wrap: break-word;
  word-break: break-word;
}
.cos-flow-icon { margin-right: 0.35rem; }

/* Academic priority cards */
.cos-academic-topic { min-width: 0; overflow-wrap: break-word; word-break: break-word; }

/* Glass panels */
.glass {
  background: rgba(22, 27, 34, 0.55);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255,255,255,0.05);
}

.hero {
  padding: 2.2rem 1.8rem;
  margin-bottom: 1.25rem;
  text-align: center;
  background: linear-gradient(135deg, rgba(109,40,217,0.35) 0%, rgba(37,99,235,0.25) 50%, rgba(6,182,212,0.15) 100%);
  border: 1px solid rgba(167, 139, 250, 0.35);
  border-radius: 20px;
  box-shadow: 0 0 40px rgba(109, 40, 217, 0.25), inset 0 1px 0 rgba(255,255,255,0.1);
  animation: pulse-glow 4s ease-in-out infinite;
}
@keyframes pulse-glow {
  0%, 100% { box-shadow: 0 0 30px rgba(109, 40, 217, 0.2); }
  50% { box-shadow: 0 0 50px rgba(59, 130, 246, 0.35); }
}
.hero h1 {
  margin: 0;
  font-size: 2.25rem;
  font-weight: 700;
  background: linear-gradient(90deg, #fff, #c4b5fd, #93c5fd);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.hero p { color: #c7d2fe; margin: 0.5rem 0 0; font-size: 1.05rem; }

.cos-card, div[data-testid="stVerticalBlockBorderWrapper"] {
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.cos-glass-card {
  background: rgba(15, 23, 42, 0.65);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(148, 163, 184, 0.15);
  border-radius: 14px;
  padding: 1rem 1.2rem;
  margin-bottom: 0.75rem;
  box-shadow: 0 4px 24px rgba(0,0,0,0.25);
}
.cos-glass-card:hover {
  border-color: rgba(167, 139, 250, 0.4);
  box-shadow: 0 0 20px rgba(109, 40, 217, 0.15);
}

.cos-chip {
  display: inline-block;
  padding: 0.22rem 0.6rem;
  margin: 0.1rem 0.25rem 0.1rem 0;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.02em;
  background: rgba(31, 41, 55, 0.8);
  border: 1px solid rgba(75, 85, 99, 0.6);
}
.cos-chip--success { background: rgba(6,78,59,0.5); border-color: #34d399; color: #a7f3d0; }
.cos-chip--warn { background: rgba(120,53,15,0.5); border-color: #fbbf24; color: #fde68a; }
.cos-chip--info { background: rgba(30,58,95,0.6); border-color: #60a5fa; color: #bfdbfe; }
.cos-chip--danger { background: rgba(127,29,29,0.5); border-color: #f87171; color: #fecaca; }
.cos-chip--neon { border-color: #a78bfa; box-shadow: 0 0 12px rgba(167,139,250,0.35); }

.cos-insight {
  background: linear-gradient(105deg, rgba(30,27,75,0.8) 0%, rgba(15,23,42,0.9) 100%);
  border: 1px solid rgba(139, 92, 246, 0.35);
  border-radius: 14px;
  padding: 0.85rem 1.1rem;
  margin-bottom: 0.55rem;
  box-shadow: 0 0 16px rgba(109, 40, 217, 0.12);
}

.cos-section-title {
  font-size: 1.1rem;
  font-weight: 600;
  color: #c4b5fd;
  margin: 1.1rem 0 0.55rem 0;
  text-shadow: 0 0 20px rgba(167, 139, 250, 0.3);
}

/* Agent pipeline */
.pipeline-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: center;
  padding: 1rem 0;
}
.pipeline-node {
  flex: 1;
  min-width: 90px;
  max-width: 140px;
  text-align: center;
  padding: 0.75rem 0.5rem;
  border-radius: 12px;
  background: rgba(15,23,42,0.7);
  border: 1px solid rgba(148,163,184,0.2);
  transition: all 0.25s ease;
}
.pipeline-node.active {
  border-color: var(--node-color, #a78bfa);
  box-shadow: 0 0 24px var(--node-glow, rgba(167,139,250,0.4));
  transform: translateY(-2px);
}
.pipeline-node.done { border-color: #34d399; }
.pipeline-node.error { border-color: #f87171; }
.pipeline-icon { font-size: 1.5rem; }
.pipeline-label { font-size: 0.72rem; font-weight: 600; margin-top: 0.25rem; color: #94a3b8; }

.priority-high { color: #f87171; font-weight: 700; }
.priority-medium { color: #fbbf24; }
.priority-low { color: #94a3b8; }

/* Priority hierarchy */
.cos-priority-urgent {
  border: 1px solid rgba(248, 113, 113, 0.55) !important;
  box-shadow: 0 0 28px rgba(248, 113, 113, 0.22), inset 0 1px 0 rgba(255,255,255,0.04);
}
.cos-priority-medium {
  border: 1px solid rgba(251, 191, 36, 0.4) !important;
  box-shadow: 0 0 18px rgba(251, 191, 36, 0.12);
}
.cos-priority-info {
  border: 1px solid rgba(96, 165, 250, 0.35) !important;
}
.cos-priority-done {
  border: 1px solid rgba(52, 211, 153, 0.35) !important;
  opacity: 0.85;
}

.cos-ai-banner {
  padding: 0.85rem 1rem;
  border-radius: 14px;
  margin-bottom: 1rem;
  font-size: 0.95rem;
  line-height: 1.45;
}
.cos-ai-badge {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.15rem 0.45rem;
  border-radius: 6px;
  background: rgba(109, 40, 217, 0.35);
  margin-right: 0.35rem;
}

.cos-context-strip {
  padding: 0.55rem 0.85rem;
  margin-bottom: 0.85rem;
  border-radius: 12px;
  background: rgba(30, 27, 75, 0.55);
  border: 1px solid rgba(139, 92, 246, 0.3);
  font-size: 0.88rem;
  color: #cbd5e1;
}

/* Highlight active nav button */
[data-testid="stSidebar"] button[kind="primary"] {
  box-shadow: 0 0 14px rgba(109, 40, 217, 0.35);
}

.cos-ext-link {
  display: inline-block;
  padding: 0.45rem 0.85rem;
  border-radius: 10px;
  background: linear-gradient(135deg, rgba(109,40,217,0.5), rgba(37,99,235,0.4));
  border: 1px solid rgba(167, 139, 250, 0.45);
  color: #e2e8f0 !important;
  text-decoration: none !important;
  font-weight: 600;
  width: 100%;
  text-align: center;
  box-sizing: border-box;
}
.cos-ext-link:hover {
  box-shadow: 0 0 16px rgba(167, 139, 250, 0.35);
}

div[data-testid="stVerticalBlockBorderWrapper"]:hover,
.cos-glass-card:hover {
  border-color: rgba(167, 139, 250, 0.45);
  box-shadow: 0 0 22px rgba(109, 40, 217, 0.18);
}

[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0f172a 0%, #0b0f17 100%);
  border-right: 1px solid rgba(148,163,184,0.1);
}
[data-testid="stSidebar"] .stExpander { margin-bottom: 0.15rem; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.35rem; }

.cos-runtime-bar {
  padding: 0.45rem 0.85rem;
  border-radius: 10px;
  margin-bottom: 0.75rem;
  font-size: 0.85rem;
  border: 1px solid rgba(148,163,184,0.2);
}
.cos-runtime-demo { background: rgba(120,53,15,0.35); border-color: #fbbf24; }
.cos-runtime-live { background: rgba(6,78,59,0.35); border-color: #34d399; }
.cos-runtime-idle { background: rgba(30,58,95,0.35); border-color: #60a5fa; }

.cos-agent-node {
  text-align: center;
  padding: 0.55rem 0.35rem;
  border-radius: 12px;
  background: rgba(15,23,42,0.75);
  border: 1px solid rgba(148,163,184,0.2);
  margin-bottom: 0.35rem;
}

body.compact-ui .block-container { padding-top: 0.5rem; }
body.compact-ui .hero { padding: 1.2rem 1rem; margin-bottom: 0.75rem; }
body.compact-ui .cos-section-title { margin: 0.6rem 0 0.35rem 0; }

/* Error cards */
.cos-error-card {
  display: flex;
  align-items: flex-start;
  gap: 0.85rem;
  padding: 1rem 1.2rem;
  border-radius: 14px;
  background: linear-gradient(105deg, rgba(127,29,29,0.4) 0%, rgba(15,23,42,0.9) 100%);
  border: 1px solid rgba(248, 113, 113, 0.4);
  box-shadow: 0 0 20px rgba(248, 113, 113, 0.15);
  margin-bottom: 1rem;
}
.cos-error-icon {
  font-size: 1.75rem;
  flex-shrink: 0;
  line-height: 1;
}
.cos-error-content {
  flex: 1;
  min-width: 0;
}
.cos-error-title {
  font-weight: 600;
  color: #fecaca;
  margin-bottom: 0.35rem;
  font-size: 0.95rem;
}
.cos-error-hint {
  color: #94a3b8;
  font-size: 0.85rem;
  line-height: 1.4;
}

/* Loading states */
.cos-loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2rem 1rem;
  border-radius: 14px;
  background: rgba(15, 23, 42, 0.5);
  border: 1px solid rgba(148, 163, 184, 0.15);
  margin: 1rem 0;
}
.cos-loading-spinner {
  font-size: 2rem;
  margin-bottom: 0.75rem;
  animation: spin 1.5s linear infinite;
}
@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
.cos-loading-message {
  color: #94a3b8;
  font-size: 0.9rem;
  font-weight: 500;
}

/* Enhanced empty states */
.cos-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2rem 1.5rem;
  text-align: center;
  border-radius: 14px;
  background: rgba(15, 23, 42, 0.4);
  border: 1px dashed rgba(148, 163, 184, 0.3);
  margin: 1rem 0;
}
.cos-empty-icon {
  font-size: 2.5rem;
  margin-bottom: 0.75rem;
  opacity: 0.7;
}
.cos-empty-message {
  font-weight: 600;
  color: #e2e8f0;
  margin-bottom: 0.35rem;
  font-size: 1rem;
}
.cos-empty-hint {
  color: #94a3b8;
  font-size: 0.85rem;
  line-height: 1.4;
}

/* Pulse animation for running agents */
@keyframes pulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.7;
    transform: scale(1.02);
  }
}

/* Orchestration panel enhancements */
.cos-orchestration-panel {
  padding: 1rem;
  border-radius: 16px;
  margin-bottom: 1rem;
}
</style>
""",
        unsafe_allow_html=True,
    )
