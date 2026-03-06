# =============================================================================
# FILENAME: bandit_semgrep_combo.py
# VERSION: 1.0
# AUTHOR: AI Assistant
# CREATED: 2026-02-03
# LAST_MODIFIED: 2026-02-03
# STATUS: EXPERIMENTAL
# 
# DESCRIPTION: Python utility file: bandit_semgrep_combo.py
# PROJECT: 
# IDEA: 
# WORKFLOW: 
# ENTRYPOINT: 
#
# USAGE: 
# FLAGS: 
# HARDENING_PROCESS: 
# PYTHON_VERSION: 3.8+
#
# DEPENDENCIES: 
# RELATED_FILES: 
# TEST_FILE: 
# CHANGE_LOG: 2026-02-03 - Initial creation
#
# LICENSE: MIT
# =============================================================================

#!/usr/bin/env python3
"""
Bandit + Semgrep Combo for Python Security Analysis
Combines Bandit and Semgrep for comprehensive vulnerability detection
"""

import subprocess
import sys
import json
import os
from pathlib import Path
from typing import Dict, List, Any


def run_bandit_scan(file_path: str) -> Dict[str, Any]:
    """Run Bandit on a specific file and return results"""
    try:
        result = subprocess.run([
            'bandit', '-r', '-f', 'json', '--quiet', file_path
        ], capture_output=True, text=True)
        
        if result.returncode in [0, 1]:  # 0 = no issues, 1 = issues found
            try:
                data = json.loads(result.stdout)
                return data
            except json.JSONDecodeError:
                return {"results": []}
        else:
            return {"results": [], "error": f"Bandit failed with return code {result.returncode}"}
    except Exception as e:
        return {"results": [], "error": str(e)}


def run_semgrep_scan(file_path: str) -> Dict[str, Any]:
    """Run Semgrep on a specific file and return results"""
    try:
        # Run semgrep with Bandit rules and security-audit rules
        result = subprocess.run([
            'semgrep', '--json', '--config=p/security-audit', '--config=p/bandit', file_path
        ], capture_output=True, text=True)
        
        if result.returncode in [0, 1]:  # 0 = no issues, 1 = issues found
            try:
                data = json.loads(result.stdout)
                return data
            except json.JSONDecodeError:
                return {"results": []}
        else:
            return {"results": [], "error": f"Semgrep failed with return code {result.returncode}: {result.stderr}"}
    except Exception as e:
        return {"results": [], "error": str(e)}


try:
    from swarm_bug_analyzer import analyze_file_with_swarm
    SWARM_AVAILABLE = True
except ImportError:
    SWARM_AVAILABLE = False
    print("Swarm analyzer not available, skipping")


def run_swarm_analyzer_scan(file_path: str) -> List[Dict[str, Any]]:
    """Run our swarm analyzer on a specific file"""
    if not SWARM_AVAILABLE:
        return []

    try:
        return analyze_file_with_swarm(file_path)
    except Exception as e:
        print(f"Error running swarm analyzer: {e}")
        return []


def combine_analysis_results(bandit_results: Dict[str, Any], 
                           semgrep_results: Dict[str, Any], 
                           swarm_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Combine results from all three analysis tools"""
    combined = {
        "bandit_results": bandit_results,
        "semgrep_results": semgrep_results,
        "swarm_analyzer_results": swarm_results,
        "summary": {
            "bandit_issue_count": len(bandit_results.get("results", [])),
            "semgrep_issue_count": len(semgrep_results.get("results", [])),
            "swarm_issue_count": len(swarm_results),
            "total_unique_issues": 0  # Will calculate based on location and type
        }
    }
    
    # Calculate unique issues across all tools
    unique_issues = set()
    
    # Add Bandit issues
    for result in bandit_results.get("results", []):
        location = f"{result.get('filename', 'unknown')}:{result.get('line_number', 0)}"
        issue_type = result.get('test_name', 'unknown')
        unique_issues.add(f"{location}:{issue_type}")
    
    # Add Semgrep issues
    for result in semgrep_results.get("results", []):
        # Extract path safely with helper function
        path = result.get('path')
        if path is None:
            extra_data = result.get('extra', {})
            location_data = extra_data.get('location', {})
            path = location_data.get('file', 'unknown')

        # Extract line number safely
        line = result.get('start', {}).get('line')
        if line is None:
            extra_data = result.get('extra', {})
            location_data = extra_data.get('location', {})
            start_data = location_data.get('start', {})
            line = start_data.get('line', 0)

        location = f"{path}:{line}"
        # Extract issue type safely
        issue_type = result.get('check_id')
        if issue_type is None:
            extra_data = result.get('extra', {})
            issue_type = extra_data.get('check_id', 'unknown')

        unique_issues.add(f"{location}:{issue_type}")
    
    # Add Swarm analyzer issues
    for result in swarm_results:
        location = f"{result.get('file_path', 'unknown')}:{result.get('line', 0)}"
        issue_type = result.get('type', 'unknown')
        unique_issues.add(f"{location}:{issue_type}")
    
    combined["summary"]["total_unique_issues"] = len(unique_issues)
    
    return combined


def sanitize_results(data: Any) -> Any:
    """
    Sanitize sensitive data before serialization to prevent exposure of secrets.
    """
    if isinstance(data, dict):
        sanitized = {}
        for key, value in data.items():
            # Redact sensitive keys
            if key.lower() in ['code', 'arguments', 'source', 'password', 'token', 'secret', 'key', 'credential', 'auth', 'api_key', 'access_token']:
                sanitized[key] = "***REDACTED***"
            else:
                sanitized[key] = sanitize_results(value)
        return sanitized
    elif isinstance(data, list):
        return [sanitize_results(item) for item in data]
    else:
        return data

def main():
    """Main function to run the Bandit + Semgrep combo analysis"""
    print("Bandit + Semgrep + Swarm Analyzer Combo")
    print("=" * 50)
    print("This tool combines three analysis engines for comprehensive Python security scanning:")
    print("- Bandit: Python-specific security linter")
    print("- Semgrep: Fast static analysis with Bandit rules")
    print("- Swarm Analyzer: Multi-persona analysis with tree-of-thought reasoning")
    print()

    if len(sys.argv) < 2:
        print("Usage: python bandit_semgrep_combo.py <python_file_or_directory>")
        print()
        print("Example: python bandit_semgrep_combo.py my_python_file.py")
        return

    target_path = sys.argv[1]
    if not os.path.exists(target_path):
        print(f"Error: Path {target_path} does not exist")
        return

    print(f"Analyzing: {target_path}")
    print()

    # Run Bandit
    print("1. Running Bandit analysis...")
    bandit_results = run_bandit_scan(target_path)
    print(f"   Bandit found {len(bandit_results.get('results', []))} issues")

    # Run Semgrep
    print("2. Running Semgrep analysis (p/security-audit + p/bandit)...")
    semgrep_results = run_semgrep_scan(target_path)
    print(f"   Semgrep found {len(semgrep_results.get('results', []))} issues")

    # Run Swarm Analyzer
    print("3. Running Swarm Analyzer...")
    swarm_results = run_swarm_analyzer_scan(target_path)
    print(f"   Swarm Analyzer found {len(swarm_results)} issues")

    # Combine results
    print("4. Combining analysis results...")
    combined_results = combine_analysis_results(bandit_results, semgrep_results, swarm_results)

    # Display summary
    summary = combined_results["summary"]
    print()
    print("ANALYSIS SUMMARY")
    print("=" * 50)
    print(f"Bandit issues:           {summary['bandit_issue_count']}")
    print(f"Semgrep issues:          {summary['semgrep_issue_count']}")
    print(f"Swarm Analyzer issues:   {summary['swarm_issue_count']}")
    print(f"Total unique issues:     {summary['total_unique_issues']}")
    print()

    # Show some sample issues from each tool
    if bandit_results.get("results"):
        print("Sample Bandit Issue:")
        sample = bandit_results["results"][0]
        print(f"  File: {sample['filename']}")
        print(f"  Line: {sample['line_number']}")
        print(f"  Issue: {sample['test_name']}")
        print(f"  Severity: {sample['issue_severity']}")
        print()

    if semgrep_results.get("results"):
        print("Sample Semgrep Issue:")
        sample = semgrep_results["results"][0]
        print(f"  File: {sample.get('path', sample.get('extra', {}).get('location', {}).get('file', 'unknown'))}")
        print(f"  Line: {sample.get('start', {}).get('line', sample.get('extra', {}).get('location', {}).get('start', {}).get('line', 'unknown'))}")
        print(f"  Issue: {sample.get('check_id', sample.get('extra', {}).get('check_id', 'unknown'))}")
        print(f"  Severity: {sample.get('severity', sample.get('extra', {}).get('severity', 'unknown'))}")
        print()

    if swarm_results:
        print("Sample Swarm Analyzer Issue:")
        sample = swarm_results[0]
        print(f"  File: {sample['file_path']}")
        print(f"  Line: {sample['line']}")
        print(f"  Issue: {sample['type']}")
        print(f"  Severity: {sample['severity']}")
        print()

    print("Analysis complete!")

    # Optionally save detailed results
    save_results = input("Do you want to save detailed results to a JSON file? (y/N): ")
    if save_results.lower() == 'y':
        output_file = f"combo_analysis_results_{Path(target_path).stem}.json"
        try:
            with open(output_file, 'w') as f:
                # Sanitize the data before saving
                sanitized_results = sanitize_results(combined_results)
                json.dump(sanitized_results, f, indent=2)
            print(f"Detailed results saved to: {output_file}")
        except IOError as e:
            print(f"Error saving results to {output_file}: {e}")


if __name__ == "__main__":
    main()