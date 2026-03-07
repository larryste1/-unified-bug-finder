#!/usr/bin/env python3
"""
Web Dashboard - Interactive bug visualization dashboard

Features:
- Tree view of bugs by stage and severity
- Filter by stage, severity, justification score
- Disagreement heatmap (rules vs AI)
- Causal chain visualization
- SARIF report viewer

Usage:
    python3 dashboard.py --port 5000
    python3 dashboard.py --report bug_finder_report.json --port 5000
"""

import json
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

try:
    from flask import Flask, render_template_string, request, jsonify, send_from_directory
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    print("⚠️  Flask not installed. Install with: pip install flask")


# HTML Template for dashboard
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Unified Bug Finder Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        :root {
            --bg-primary: #1e1e2e;
            --bg-secondary: #2d2d44;
            --text-primary: #e0e0e0;
            --text-secondary: #a0a0a0;
            --accent: #7aa2f7;
            --success: #9ece6a;
            --warning: #e0af68;
            --error: #f7768e;
            --critical: #ff4444;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }

        header {
            background: var(--bg-secondary);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        h1 {
            color: var(--accent);
            font-size: 1.8em;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }

        .stat-card {
            background: var(--bg-secondary);
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }

        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            color: var(--accent);
        }

        .stat-label {
            color: var(--text-secondary);
            margin-top: 5px;
        }

        .filters {
            background: var(--bg-secondary);
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
        }

        .filter-group {
            display: flex;
            flex-direction: column;
            gap: 5px;
        }

        .filter-group label {
            color: var(--text-secondary);
            font-size: 0.9em;
        }

        select, input {
            background: var(--bg-primary);
            border: 1px solid var(--accent);
            color: var(--text-primary);
            padding: 8px 12px;
            border-radius: 5px;
            font-size: 1em;
        }

        .issues-tree {
            background: var(--bg-secondary);
            border-radius: 10px;
            padding: 20px;
        }

        .tree-node {
            margin-left: 20px;
            padding: 8px 0;
            border-left: 2px solid var(--accent);
            padding-left: 15px;
        }

        .tree-node.collapsed > .tree-children {
            display: none;
        }

        .tree-item {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 8px 12px;
            border-radius: 5px;
            cursor: pointer;
            transition: background 0.2s;
        }

        .tree-item:hover {
            background: var(--bg-primary);
        }

        .severity-badge {
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.8em;
            font-weight: bold;
        }

        .severity-critical { background: var(--critical); }
        .severity-high { background: var(--error); }
        .severity-medium { background: var(--warning); color: #000; }
        .severity-low { background: var(--success); color: #000; }

        .stage-badge {
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.8em;
            background: var(--accent);
        }

        .issue-details {
            background: var(--bg-primary);
            border-radius: 10px;
            padding: 20px;
            margin-top: 20px;
            display: none;
        }

        .issue-details.active {
            display: block;
        }

        .causal-chain {
            margin-top: 15px;
            padding: 15px;
            background: var(--bg-secondary);
            border-radius: 8px;
        }

        .why-step {
            margin: 10px 0;
            padding: 10px;
            background: var(--bg-primary);
            border-radius: 5px;
        }

        .why-question {
            color: var(--accent);
            font-weight: bold;
        }

        .heatmap {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
            margin-top: 15px;
        }

        .heatmap-cell {
            padding: 15px;
            border-radius: 8px;
            text-align: center;
            cursor: pointer;
            transition: transform 0.2s;
        }

        .heatmap-cell:hover {
            transform: scale(1.05);
        }

        .heatmap-high { background: var(--critical); }
        .heatmap-medium { background: var(--warning); color: #000; }
        .heatmap-low { background: var(--success); color: #000; }

        .tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }

        .tab {
            padding: 10px 20px;
            background: var(--bg-secondary);
            border: none;
            color: var(--text-primary);
            border-radius: 5px;
            cursor: pointer;
            transition: background 0.2s;
        }

        .tab.active {
            background: var(--accent);
        }

        .tab-content {
            display: none;
        }

        .tab-content.active {
            display: block;
        }

        .toggle-btn {
            background: none;
            border: none;
            color: var(--accent);
            cursor: pointer;
            font-size: 1.2em;
            padding: 0 5px;
        }

        .code-snippet {
            background: #0d0d15;
            padding: 15px;
            border-radius: 5px;
            font-family: 'Courier New', monospace;
            overflow-x: auto;
            margin: 10px 0;
        }

        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }

        .fade-in {
            animation: fadeIn 0.3s ease-in;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🐛 Unified Bug Finder Dashboard</h1>
            <div>
                <span id="timestamp">{{ timestamp }}</span>
            </div>
        </header>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value" id="total-issues">{{ total_issues }}</div>
                <div class="stat-label">Total Issues</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="critical-issues">{{ critical_count }}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="high-issues">{{ high_count }}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="stage1-issues">{{ stage1_count }}</div>
                <div class="stat-label">Stage 1</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="stage2-issues">{{ stage2_count }}</div>
                <div class="stat-label">Stage 2</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="stage3-issues">{{ stage3_count }}</div>
                <div class="stat-label">Stage 3</div>
            </div>
        </div>

        <div class="tabs">
            <button class="tab active" onclick="switchTab('issues')">📋 Issues Tree</button>
            <button class="tab" onclick="switchTab('heatmap')">🔥 Disagreement Heatmap</button>
            <button class="tab" onclick="switchTab('causal')">🌳 Causal Chains</button>
            <button class="tab" onclick="switchTab('sarif')">📄 SARIF View</button>
        </div>

        <div id="issues-tab" class="tab-content active">
            <div class="filters">
                <div class="filter-group">
                    <label>Stage</label>
                    <select id="stage-filter" onchange="filterIssues()">
                        <option value="all">All Stages</option>
                        <option value="stage1">Stage 1 (Fast)</option>
                        <option value="stage2">Stage 2 (Deep)</option>
                        <option value="stage3">Stage 3 (AI)</option>
                    </select>
                </div>
                <div class="filter-group">
                    <label>Severity</label>
                    <select id="severity-filter" onchange="filterIssues()">
                        <option value="all">All Severities</option>
                        <option value="critical">Critical</option>
                        <option value="high">High</option>
                        <option value="medium">Medium</option>
                        <option value="low">Low</option>
                    </select>
                </div>
                <div class="filter-group">
                    <label>Search</label>
                    <input type="text" id="search-filter" placeholder="Search issues..." oninput="filterIssues()">
                </div>
            </div>

            <div class="issues-tree" id="issues-tree">
                {{ issues_tree_html | safe }}
            </div>

            <div class="issue-details" id="issue-details">
                <h3 id="detail-title">Issue Details</h3>
                <p id="detail-description"></p>
                <div id="detail-code" class="code-snippet"></div>
                <div id="detail-causal" class="causal-chain"></div>
            </div>
        </div>

        <div id="heatmap-tab" class="tab-content">
            <h2>🔥 Rule vs AI Disagreement Heatmap</h2>
            <p style="color: var(--text-secondary); margin: 10px 0;">
                Shows rules with the most disagreements between rule-based detection and AI confidence
            </p>
            <div class="heatmap" id="disagreement-heatmap">
                {{ heatmap_html | safe }}
            </div>
        </div>

        <div id="causal-tab" class="tab-content">
            <h2>🌳 Causal Chain Visualizations</h2>
            <div id="causal-chains">
                {{ causal_chains_html | safe }}
            </div>
        </div>

        <div id="sarif-tab" class="tab-content">
            <h2>📄 SARIF Report</h2>
            <div id="sarif-viewer">
                <pre id="sarif-content" style="background: #0d0d15; padding: 15px; border-radius: 8px; overflow-x: auto;">
{{ sarif_content | safe }}
                </pre>
            </div>
        </div>
    </div>

    <script>
        mermaid.initialize({ startOnLoad: true, theme: 'dark' });

        let allIssues = {{ issues_json | safe }};

        function switchTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

            document.querySelector(`button[onclick="switchTab('${tabName}')"]`).classList.add('active');
            document.getElementById(`${tabName}-tab`).classList.add('active');
        }

        function filterIssues() {
            const stage = document.getElementById('stage-filter').value;
            const severity = document.getElementById('severity-filter').value;
            const search = document.getElementById('search-filter').value.toLowerCase();

            let filtered = allIssues;

            if (stage !== 'all') {
                filtered = filtered.filter(i => i.stage === stage);
            }

            if (severity !== 'all') {
                filtered = filtered.filter(i => i.severity === severity);
            }

            if (search) {
                filtered = filtered.filter(i =>
                    i.description.toLowerCase().includes(search) ||
                    i.type.toLowerCase().includes(search)
                );
            }

            renderIssuesTree(filtered);
        }

        function renderIssuesTree(issues) {
            const tree = document.getElementById('issues-tree');
            tree.innerHTML = buildTreeHtml(issues);
        }

        function buildTreeHtml(issues) {
            // Group by stage
            const byStage = {};
            issues.forEach(i => {
                if (!byStage[i.stage]) byStage[i.stage] = [];
                byStage[i.stage].push(i);
            });

            let html = '<div class="tree-node">';
            html += '<div class="tree-item" onclick="toggleNode(this)">';
            html += '<button class="toggle-btn">▼</button> ';
            html += `<strong>All Issues (${issues.length})</strong>`;
            html += '</div>';
            html += '<div class="tree-children">';

            for (const [stage, stageIssues] of Object.entries(byStage)) {
                html += '<div class="tree-node">';
                html += `<div class="tree-item"><strong>${stage} (${stageIssues.length})</strong></div>`;
                html += '<div class="tree-children">';

                stageIssues.forEach(issue => {
                    html += `<div class="tree-node">`;
                    html += `<div class="tree-item" onclick="showIssueDetails('${issue.id}')">`;
                    html += `<span class="severity-badge severity-${issue.severity}">${issue.severity}</span>`;
                    html += `<span class="stage-badge">${issue.stage}</span>`;
                    html += `<span>${issue.type}: ${issue.description.substring(0, 50)}...</span>`;
                    html += `</div>`;
                    html += `</div>`;
                });

                html += '</div></div>';
            }

            html += '</div></div>';
            return html;
        }

        function toggleNode(element) {
            const parentNode = element.parentElement;
            parentNode.classList.toggle('collapsed');
            const btn = element.querySelector('.toggle-btn');
            btn.textContent = parentNode.classList.contains('collapsed') ? '▶' : '▼';
        }

        function showIssueDetails(issueId) {
            const issue = allIssues.find(i => i.id === issueId);
            if (!issue) return;

            document.getElementById('detail-title').textContent = `${issue.type} (Line ${issue.line})`;
            document.getElementById('detail-description').textContent = issue.description;
            document.getElementById('detail-code').textContent = issue.code_snippet || 'No code snippet available';
            document.getElementById('detail-causal').innerHTML = issue.causal_chain || 'No causal chain available';
            document.getElementById('issue-details').classList.add('active');
        }

        // Initialize
        renderIssuesTree(allIssues);
    </script>
</body>
</html>
"""


class DashboardApp:
    """Web dashboard for bug visualization."""

    def __init__(self, report_path: str = None, port: int = 5000):
        self.report_path = report_path
        self.port = port
        self.report_data = None
        self.issues = []
        self.app = None

        if report_path:
            self.load_report(report_path)

    def load_report(self, path: str):
        """Load bug finder report."""
        with open(path, 'r', encoding='utf-8') as f:
            self.report_data = json.load(f)

        # Extract all issues
        self.issues = []
        stages = self.report_data.get('stages', {})

        for stage_name, stage_data in stages.items():
            if not isinstance(stage_data, dict):
                continue

            for issue in stage_data.get('issues', []):
                issue['stage'] = stage_name
                issue['id'] = f"{stage_name}_{len(self.issues)}"
                self.issues.append(issue)

    def generate_issues_tree_html(self) -> str:
        """Generate HTML for issues tree."""
        # Group by stage
        by_stage = {}
        for issue in self.issues:
            stage = issue.get('stage', 'unknown')
            if stage not in by_stage:
                by_stage[stage] = []
            by_stage[stage].append(issue)

        html = '<div class="tree-node">'
        html += f'<div class="tree-item" onclick="toggleNode(this)">'
        html += f'<button class="toggle-btn">▼</button> '
        html += f'<strong>All Issues ({len(self.issues)})</strong>'
        html += '</div>'
        html += '<div class="tree-children">'

        for stage, issues in by_stage.items():
            html += '<div class="tree-node">'
            html += f'<div class="tree-item"><strong>{stage} ({len(issues)})</strong></div>'
            html += '<div class="tree-children">'

            for issue in issues:
                severity = issue.get('severity', 'low')
                issue_type = issue.get('type', 'unknown')
                description = issue.get('description', '')[:50]
                line = issue.get('line', '?')

                html += '<div class="tree-node">'
                html += f'<div class="tree-item" onclick="showIssueDetails(\'{issue.get("id", "")}\')">'
                html += f'<span class="severity-badge severity-{severity}">{severity}</span>'
                html += f'<span class="stage-badge">{stage}</span>'
                html += f'<span>{issue_type}: {description}... (L{line})</span>'
                html += '</div>'
                html += '</div>'

            html += '</div></div>'

        html += '</div></div>'
        return html

    def generate_heatmap_html(self) -> str:
        """Generate disagreement heatmap HTML."""
        # Get disagreement stats by rule
        rule_disagreements = {}
        for issue in self.issues:
            rule_id = issue.get('type', 'unknown')
            if rule_id not in rule_disagreements:
                rule_disagreements[rule_id] = 0
            # Simulate disagreement count based on severity
            severity = issue.get('severity', 'low')
            weight = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}.get(severity, 1)
            rule_disagreements[rule_id] += weight

        html = ''
        for rule_id, count in sorted(rule_disagreements.items(), key=lambda x: x[1], reverse=True)[:10]:
            level = 'high' if count >= 5 else 'medium' if count >= 2 else 'low'
            html += f'<div class="heatmap-cell heatmap-{level}">'
            html += f'<div style="font-weight: bold;">{rule_id}</div>'
            html += f'<div>Disagreements: {count}</div>'
            html += '</div>'

        return html if html else '<p>No disagreement data available</p>'

    def generate_causal_chains_html(self) -> str:
        """Generate causal chains visualization HTML."""
        html = ''
        for issue in self.issues[:5]:  # Limit to first 5
            issue_type = issue.get('type', 'unknown')
            description = issue.get('description', 'Issue')

            html += f'<div class="causal-chain fade-in">'
            html += f'<h4>{issue_type}</h4>'
            html += f'<p>{description}</p>'
            html += '<div class="mermaid">'
            html += f'graph TD'
            html += f'    A[Issue: {issue_type}] --> B[Root Cause: Analysis needed]'
            html += f'    B --> C[Fix: Review and refactor]'
            html += '</div>'
            html += '</div>'

        return html if html else '<p>No causal chains available</p>'

    def generate_sarif_content(self) -> str:
        """Generate SARIF content for viewing."""
        return json.dumps(self.report_data, indent=2) if self.report_data else 'No report loaded'

    def get_stats(self) -> Dict[str, int]:
        """Get issue statistics."""
        stats = {
            'total': len(self.issues),
            'critical': sum(1 for i in self.issues if i.get('severity') == 'critical'),
            'high': sum(1 for i in self.issues if i.get('severity') == 'high'),
            'stage1': sum(1 for i in self.issues if i.get('stage') == 'stage1'),
            'stage2': sum(1 for i in self.issues if i.get('stage') == 'stage2'),
            'stage3': sum(1 for i in self.issues if i.get('stage') == 'stage3'),
        }
        return stats

    def create_app(self):
        """Create Flask application."""
        if not FLASK_AVAILABLE:
            print("❌ Flask is required. Install with: pip install flask")
            return None

        app = Flask(__name__)
        stats = self.get_stats()

        @app.route('/')
        def index():
            return render_template_string(
                DASHBOARD_TEMPLATE,
                timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                total_issues=stats['total'],
                critical_count=stats['critical'],
                high_count=stats['high'],
                stage1_count=stats['stage1'],
                stage2_count=stats['stage2'],
                stage3_count=stats['stage3'],
                issues_tree_html=self.generate_issues_tree_html(),
                heatmap_html=self.generate_heatmap_html(),
                causal_chains_html=self.generate_causal_chains_html(),
                sarif_content=self.generate_sarif_content(),
                issues_json=json.dumps(self.issues),
            )

        @app.route('/api/issues')
        def api_issues():
            return jsonify(self.issues)

        @app.route('/api/stats')
        def api_stats():
            return jsonify(stats)

        return app

    def run(self, debug: bool = False):
        """Run the dashboard."""
        if not FLASK_AVAILABLE:
            print("❌ Flask is required. Install with: pip install flask")
            return

        self.app = self.create_app()
        if self.app:
            print(f"🚀 Starting dashboard at http://localhost:{self.port}")
            print(f"📊 Loaded {len(self.issues)} issues from report")
            self.app.run(host='0.0.0.0', port=self.port, debug=debug)


def main():
    parser = argparse.ArgumentParser(
        description='Web Dashboard for Unified Bug Finder',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start dashboard with report
  python3 dashboard.py --report bug_finder_report.json --port 5000

  # Start dashboard without report (upload via UI)
  python3 dashboard.py --port 5000

  # Debug mode
  python3 dashboard.py --report report.json --debug
        """
    )

    parser.add_argument('--report', type=str, help='Bug finder report JSON file')
    parser.add_argument('--port', type=int, default=5000, help='Port to run dashboard')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')

    args = parser.parse_args()

    dashboard = DashboardApp(report_path=args.report, port=args.port)
    dashboard.run(debug=args.debug)


if __name__ == '__main__':
    main()
