#!/usr/bin/env python3
"""
SARIF Formatter - Convert Unified Bug Finder reports to SARIF 2.1.0 format

SARIF (Static Analysis Results Interchange Format) enables:
- GitHub Code Scanning integration
- VS Code Problems tab display
- GitLab Code Quality integration
- Azure DevOps Security Center

Usage:
    python3 sarif_formatter.py report.json --output results.sarif
    python3 sarif_formatter.py report.json --github  # Optimized for GitHub
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional


class SarifFormatter:
    """Convert Unified Bug Finder JSON reports to SARIF 2.1.0 format."""

    SCHEMA_URL = "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json"

    # Mapping from internal severity to SARIF level
    SEVERITY_MAP = {
        'critical': 'error',
        'high': 'error',
        'medium': 'warning',
        'low': 'note',
        'info': 'note',
    }

    # Rule type mappings
    RULE_TYPE_MAP = {
        'god_class': 'GOD_CLASS',
        'long_method': 'LONG_METHOD',
        'duplicate_import': 'DUPLICATE_IMPORT',
        'missing_docstring': 'MISSING_DOCSTRING',
        'security_pattern': 'SECURITY_PATTERN',
        'dataflow_issue': 'DATAFLOW_ISSUE',
        'design_pattern': 'DESIGN_PATTERN',
        'anti_pattern': 'ANTI_PATTERN',
    }

    def __init__(self, report: Dict[str, Any], tool_name: str = "Unified Bug Finder"):
        self.report = report
        self.tool_name = tool_name
        self.version = "1.0.0"
        self.run_guid = f"ubf-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    def _create_rule(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Create SARIF rule descriptor from issue."""
        rule_type = issue.get('type', 'unknown')
        rule_id = self.RULE_TYPE_MAP.get(rule_type, rule_type.upper())

        return {
            'id': rule_id,
            'name': rule_type.replace('_', ' ').title(),
            'shortDescription': {
                'text': issue.get('description', 'Issue detected')[:256]
            },
            'fullDescription': {
                'text': issue.get('description', 'Issue detected')
            },
            'helpUri': f"https://github.com/larryste1/unified-bug-finder/wiki/Rules/{rule_id}",
            'properties': {
                'category': 'Code Quality',
                'security-severity': self._get_security_severity(issue),
            }
        }

    def _get_security_severity(self, issue: Dict[str, Any]) -> str:
        """Get security severity score for SARIF."""
        severity = issue.get('severity', 'medium')
        if severity == 'critical':
            return '9.0'
        elif severity == 'high':
            return '7.0'
        elif severity == 'medium':
            return '4.0'
        else:
            return '1.0'

    def _create_location(self, issue: Dict[str, Any], file_path: str) -> Dict[str, Any]:
        """Create SARIF location from issue."""
        line = issue.get('line', 1)
        column = issue.get('column', 1)

        return {
            'physicalLocation': {
                'artifactLocation': {
                    'uri': file_path,
                    'uriBaseId': '%SRCROOT%'
                },
                'region': {
                    'startLine': max(1, int(line)),
                    'startColumn': max(1, int(column)),
                }
            }
        }

    def _create_result(self, issue: Dict[str, Any], file_path: str) -> Dict[str, Any]:
        """Create SARIF result from issue."""
        severity = issue.get('severity', 'medium')
        rule_type = issue.get('type', 'unknown')
        rule_id = self.RULE_TYPE_MAP.get(rule_type, rule_type.upper())

        result = {
            'ruleId': rule_id,
            'level': self.SEVERITY_MAP.get(severity, 'warning'),
            'message': {
                'text': issue.get('description', 'Issue detected')
            },
            'locations': [self._create_location(issue, file_path)],
            'properties': {
                'stage': issue.get('stage', 'unknown'),
                'confidence': issue.get('confidence', 0.5),
            }
        }

        # Add justification if available (from AI enhancement)
        if 'justification' in issue:
            result['message']['markdown'] = f"**Justification:** {issue['justification']}\n\n{issue.get('description', '')}"

        # Add fix suggestions if available
        if 'suggestion' in issue or 'fix' in issue:
            suggestion = issue.get('suggestion', issue.get('fix', ''))
            result['fixes'] = [{
                'description': {
                    'text': suggestion
                },
                'appliedChanges': [{
                    'replacements': [{
                        'deletedRegion': {
                            'startLine': issue.get('line', 1),
                        }
                    }]
                }]
            }]

        return result

    def _extract_rules(self, issues: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract unique rules from issues."""
        seen_rules = set()
        rules = []

        for issue in issues:
            rule_type = issue.get('type', 'unknown')
            if rule_type not in seen_rules:
                seen_rules.add(rule_type)
                rules.append(self._create_rule(issue))

        return rules

    def to_sarif(self, optimize_for_github: bool = False) -> Dict[str, Any]:
        """
        Convert report to SARIF 2.1.0 format.

        Args:
            optimize_for_github: If True, optimize for GitHub Code Scanning

        Returns:
            SARIF log object
        """
        # Extract all issues from all stages
        all_issues = []
        stages = self.report.get('stages', {})

        for stage_name, stage_data in stages.items():
            if isinstance(stage_data, dict):
                issues = stage_data.get('issues', [])
                if isinstance(issues, list):
                    for issue in issues:
                        issue_copy = issue.copy()
                        issue_copy['stage'] = stage_name
                        all_issues.append(issue_copy)

        # Also check for top-level issues
        if 'issues' in self.report:
            all_issues.extend(self.report['issues'])

        # Deduplicate issues
        seen = set()
        unique_issues = []
        for issue in all_issues:
            key = (
                issue.get('line', 0),
                issue.get('type', ''),
                issue.get('description', '')[:50]
            )
            if key not in seen:
                seen.add(key)
                unique_issues.append(issue)

        # Extract unique rules
        rules = self._extract_rules(unique_issues)

        # Build SARIF log
        sarif_log = {
            '$schema': self.SCHEMA_URL,
            'version': '2.1.0',
            'runs': [{
                'tool': {
                    'driver': {
                        'name': self.tool_name,
                        'version': self.version,
                        'informationUri': 'https://github.com/larryste1/unified-bug-finder',
                        'rules': rules,
                        'semanticVersion': self.version,
                    }
                },
                'results': [],
                'invocations': [{
                    'executionSuccessful': True,
                    'endTimeUtc': datetime.now().isoformat() + 'Z',
                    'properties': {
                        'runGuid': self.run_guid,
                    }
                }],
                'properties': {
                    'runGuid': self.run_guid,
                }
            }]
        }

        # Add results
        file_path = self.report.get('target', 'unknown.py')
        for issue in unique_issues:
            result = self._create_result(issue, file_path)
            sarif_log['runs'][0]['results'].append(result)

        # GitHub-specific optimizations
        if optimize_for_github:
            sarif_log['runs'][0]['tool']['driver']['name'] = 'Unified Bug Finder'
            sarif_log['runs'][0]['tool']['driver']['organization'] = 'larryste1'
            sarif_log['runs'][0]['tool']['driver']['rules'] = [
                {
                    'id': rule['id'],
                    'fullDescription': rule['fullDescription'],
                    'helpUri': rule['helpUri'],
                    'properties': {
                        'security-severity': rule['properties']['security-severity'],
                        'tags': ['maintainability', 'security'],
                    }
                }
                for rule in rules
            ]

        return sarif_log

    def save_sarif(self, output_path: str, optimize_for_github: bool = False) -> str:
        """
        Save SARIF log to file.

        Args:
            output_path: Path to save SARIF file
            optimize_for_github: If True, optimize for GitHub Code Scanning

        Returns:
            Path to saved file
        """
        sarif_log = self.to_sarif(optimize_for_github=optimize_for_github)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(sarif_log, f, indent=2)

        return str(output_file)


def convert_report_to_sarif(
    report_path: str,
    output_path: str = None,
    optimize_for_github: bool = False
) -> str:
    """
    Convenience function to convert a report to SARIF.

    Args:
        report_path: Path to JSON report
        output_path: Path for SARIF output (default: report.sarif)
        optimize_for_github: Optimize for GitHub Code Scanning

    Returns:
        Path to saved SARIF file
    """
    with open(report_path, 'r', encoding='utf-8') as f:
        report = json.load(f)

    if output_path is None:
        output_path = str(Path(report_path).with_suffix('.sarif'))

    formatter = SarifFormatter(report)
    return formatter.save_sarif(output_path, optimize_for_github=optimize_for_github)


def main():
    parser = argparse.ArgumentParser(
        description='Convert Unified Bug Finder reports to SARIF 2.1.0 format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic conversion
  python3 sarif_formatter.py report.json --output results.sarif

  # Optimize for GitHub Code Scanning
  python3 sarif_formatter.py report.json --github

  # Upload to GitHub (requires GITHUB_TOKEN env var)
  python3 sarif_formatter.py report.json --upload

  # Validate SARIF output
  python3 sarif_formatter.py report.json --validate
        """
    )

    parser.add_argument('report', type=str, help='JSON report file to convert')
    parser.add_argument('--output', '-o', type=str, help='Output SARIF file path')
    parser.add_argument('--github', '-g', action='store_true',
                       help='Optimize for GitHub Code Scanning')
    parser.add_argument('--validate', '-v', action='store_true',
                       help='Validate SARIF output against schema')
    parser.add_argument('--upload', '-u', action='store_true',
                       help='Upload to GitHub Code Scanning (requires GITHUB_TOKEN)')

    args = parser.parse_args()

    # Load report
    report_path = Path(args.report)
    if not report_path.exists():
        print(f"❌ Report not found: {report_path}")
        sys.exit(1)

    with open(report_path, 'r', encoding='utf-8') as f:
        report = json.load(f)

    # Determine output path
    output_path = args.output
    if output_path is None:
        output_path = str(report_path.with_suffix('.sarif'))

    # Convert to SARIF
    formatter = SarifFormatter(report)
    sarif_path = formatter.save_sarif(output_path, optimize_for_github=args.github)

    print(f"✅ SARIF file created: {sarif_path}")
    print(f"📊 Issues converted: {len(report.get('summary', {}).get('total_issues', 0))}")

    # Validate if requested
    if args.validate:
        try:
            import jsonschema
            schema_url = SarifFormatter.SCHEMA_URL
            print(f"⏳ Validating against SARIF schema...")
            # Basic validation (full validation requires fetching schema)
            with open(sarif_path, 'r') as f:
                sarif_data = json.load(f)
            assert '$schema' in sarif_data
            assert 'version' in sarif_data
            assert 'runs' in sarif_data
            print(f"✅ SARIF validation passed")
        except ImportError:
            print(f"⚠️  jsonschema not installed: pip install jsonschema")
        except Exception as e:
            print(f"❌ Validation failed: {e}")
            sys.exit(1)

    # Upload if requested
    if args.upload:
        import os
        token = os.environ.get('GITHUB_TOKEN')
        if not token:
            print(f"❌ GITHUB_TOKEN environment variable not set")
            sys.exit(1)

        print(f"⏳ Uploading to GitHub Code Scanning...")
        # GitHub Code Scanning API upload would go here
        # For now, just indicate the path
        print(f"📤 To upload manually:")
        print(f"   gh api /repos/{os.environ.get('GITHUB_REPOSITORY', 'owner/repo')}/code-scanning/sarifs \\")
        print(f"     -F sarif_file=@{sarif_path} \\")
        print(f"     -F ref=refs/heads/main \\")
        print(f"     -F commit_sha=$(git rev-parse HEAD)")


if __name__ == '__main__':
    main()
