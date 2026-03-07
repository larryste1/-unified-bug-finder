#!/usr/bin/env python3
"""
Causal Chain Analyzer - Generate causal reasoning trees for bugs

Features:
- 5-Whys analysis automation
- Root cause identification
- Fix recommendation with causal chain
- Mermaid tree diagram export

Usage:
    python3 causal_chain.py --issue "God class detected" --file script.py --line 10
    python3 causal_chain.py --report analysis_report.json --output causal_report.md
    python3 causal_chain.py --mermaid --output diagram.md
"""

import json
import argparse
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class CausalNode:
    """A node in the causal chain."""
    level: int
    question: str
    answer: str
    evidence: str
    confidence: float


@dataclass
class CausalChain:
    """Complete causal chain for an issue."""
    issue_id: str
    issue_type: str
    description: str
    file_path: str
    line_number: int
    chain: List[CausalNode]
    root_cause: str
    fix_recommendation: str
    fix_priority: str
    generated_at: str


class CausalChainAnalyzer:
    """Generate causal reasoning chains for bugs."""

    # 5-Whys question templates by issue type
    WHY_TEMPLATES = {
        'god_class': [
            "Why does this class have so many methods?",
            "Why are these responsibilities grouped together?",
            "Why wasn't this split earlier?",
            "Why do these methods need access to the same data?",
            "Why is the data shared across all these methods?",
        ],
        'long_method': [
            "Why is this method so long?",
            "Why are these operations in the same method?",
            "Why wasn't this extracted into smaller methods?",
            "Why do these operations need to be sequential?",
            "Why is the control flow so complex?",
        ],
        'security_pattern': [
            "Why is this dangerous pattern being used?",
            "Why wasn't a safer alternative chosen?",
            "Why is user input reaching this sink?",
            "Why is validation missing?",
            "Why is this code path reachable from external input?",
        ],
        'duplicate_import': [
            "Why is this module imported multiple times?",
            "Why wasn't the duplicate caught earlier?",
            "Why are imports scattered?",
            "Why is there no import organization?",
            "Why does the code structure allow this?",
        ],
        'missing_docstring': [
            "Why is documentation missing?",
            "Why wasn't this required by CI/CD?",
            "Why is the purpose unclear?",
            "Why wasn't this caught in code review?",
            "Why is maintainability not prioritized?",
        ],
    }

    # Default templates for unknown issue types
    DEFAULT_TEMPLATES = [
        "Why does this issue exist?",
        "Why wasn't this prevented?",
        "Why wasn't this caught earlier?",
        "Why does the code allow this?",
        "Why is this pattern present?",
    ]

    # Fix recommendations by issue type
    FIX_TEMPLATES = {
        'god_class': {
            'root_cause': 'Violation of Single Responsibility Principle',
            'fix': 'Extract focused helper classes, each with one clear responsibility',
            'priority': 'P1-High',
        },
        'long_method': {
            'root_cause': 'Method handles multiple operations without decomposition',
            'fix': 'Extract smaller methods with descriptive names for each logical operation',
            'priority': 'P2-Medium',
        },
        'security_pattern': {
            'root_cause': 'Unsafe pattern without proper validation or sanitization',
            'fix': 'Replace with safe alternative or add input validation and sanitization',
            'priority': 'P0-Critical',
        },
        'duplicate_import': {
            'root_cause': 'Poor import organization and lack of linting',
            'fix': 'Consolidate imports at top of file, use import linter',
            'priority': 'P3-Low',
        },
        'missing_docstring': {
            'root_cause': 'Documentation not enforced in development workflow',
            'fix': 'Add docstrings and enable docstring linting in CI/CD',
            'priority': 'P3-Low',
        },
    }

    def __init__(self):
        self.chains: List[CausalChain] = []

    def analyze_issue(
        self,
        issue_type: str,
        description: str,
        file_path: str,
        line_number: int,
        code_context: str = None,
        custom_whys: List[str] = None,
    ) -> CausalChain:
        """
        Generate a causal chain for an issue using 5-Whys analysis.

        Args:
            issue_type: Type of issue (god_class, long_method, etc.)
            description: Issue description
            file_path: File containing the issue
            line_number: Line number of the issue
            code_context: Relevant code snippet
            custom_whys: Custom why questions (overrides templates)

        Returns:
            Complete CausalChain object
        """
        # Get why templates
        templates = custom_whys or self.WHY_TEMPLATES.get(
            issue_type, self.DEFAULT_TEMPLATES
        )

        # Generate causal chain
        chain = []
        current_answer = description

        for i, why in enumerate(templates[:5]):
            # Generate answer based on issue type and context
            answer = self._generate_answer(
                issue_type, why, current_answer, code_context, i
            )

            node = CausalNode(
                level=i + 1,
                question=why,
                answer=answer,
                evidence=code_context[:100] if code_context else "Code analysis",
                confidence=0.9 - (i * 0.1),  # Confidence decreases with depth
            )
            chain.append(node)
            current_answer = answer

        # Get fix recommendation
        fix_info = self.FIX_TEMPLATES.get(issue_type, {
            'root_cause': 'Pattern detected that violates best practices',
            'fix': 'Review and refactor according to coding standards',
            'priority': 'P2-Medium',
        })

        # Create causal chain
        causal_chain = CausalChain(
            issue_id=f"cc_{len(self.chains) + 1}",
            issue_type=issue_type,
            description=description,
            file_path=file_path,
            line_number=line_number,
            chain=chain,
            root_cause=fix_info['root_cause'],
            fix_recommendation=fix_info['fix'],
            fix_priority=fix_info['priority'],
            generated_at=datetime.now().isoformat(),
        )

        self.chains.append(causal_chain)
        return causal_chain

    def _generate_answer(
        self,
        issue_type: str,
        why: str,
        context: str,
        code: str,
        depth: int,
    ) -> str:
        """Generate an answer for a why question based on context."""
        # Simple rule-based answer generation
        answers_by_depth = {
            0: {
                'god_class': 'The class accumulates methods over time as features are added',
                'long_method': 'The method grew as more edge cases and features were added',
                'security_pattern': 'Developer used convenient but unsafe pattern',
                'duplicate_import': 'Multiple developers added imports without coordination',
                'missing_docstring': 'Developer focused on functionality over documentation',
            },
            1: {
                'god_class': 'Related features are grouped by data access rather than responsibility',
                'long_method': 'Operations are sequential and seem related at surface level',
                'security_pattern': 'No security review or secure coding guidelines enforced',
                'duplicate_import': 'No import organization policy or automated enforcement',
                'missing_docstring': 'No documentation requirement in definition of done',
            },
            2: {
                'god_class': 'Refactoring was deprioritized in favor of feature delivery',
                'long_method': 'Extraction requires understanding dependencies between operations',
                'security_pattern': 'Security tools not integrated into development workflow',
                'duplicate_import': 'Code review didn\'t catch the duplication',
                'missing_docstring': 'Code review focused on functionality, not maintainability',
            },
            3: {
                'god_class': 'Technical debt accumulated without tracking or remediation',
                'long_method': 'Complexity grew gradually, each addition seemed small',
                'security_pattern': 'Security not prioritized in team culture and training',
                'duplicate_import': 'No automated linting to catch such issues',
                'missing_docstring': 'Maintainability metrics not tracked or reported',
            },
            4: {
                'god_class': 'Lack of architectural governance and code quality gates',
                'long_method': 'No code complexity limits enforced in CI/CD pipeline',
                'security_pattern': 'Security requirements not embedded in development process',
                'duplicate_import': 'Quality gates focus on tests, not code organization',
                'missing_docstring': 'Team culture values working code over maintainable code',
            },
        }

        depth_answers = answers_by_depth.get(depth, {})
        return depth_answers.get(
            issue_type,
            f"Systemic issue: {why.lower().replace('why', 'because').replace('?', '')}"
        )

    def to_mermaid(self, chain: CausalChain = None) -> str:
        """
        Convert causal chain to Mermaid flowchart.

        Args:
            chain: Specific chain to convert (or latest if None)

        Returns:
            Mermaid diagram syntax
        """
        if chain is None:
            chain = self.chains[-1] if self.chains else None

        if not chain:
            return "%% No causal chains to render"

        lines = [
            "```mermaid",
            "graph TD",
            f"    A[<b>Issue:</b> {chain.issue_type}] ",
            f"    A --> B[<b>Description:</b> {chain.description[:50]}...]",
        ]

        # Add 5-whys chain
        prev_node = "B"
        for i, node in enumerate(chain.chain):
            node_id = chr(ord('C') + i)
            question_short = node.question.replace('Why', 'Why').replace('?', '')[:40]
            answer_short = node.answer[:40]
            lines.append(
                f"    {prev_node} --> {node_id}[<b>Q{node.level}:</b> {question_short}<br/><b>A:</b> {answer_short}]"
            )
            prev_node = node_id

        # Add root cause and fix
        lines.append(f"    {prev_node} --> RC[<b>Root Cause:</b> {chain.root_cause}]")
        lines.append(f"    RC --> FIX[<b>Fix:</b> {chain.fix_recommendation}]")
        lines.append(f"    style FIX fill:#90EE90")
        lines.append("```")

        return '\n'.join(lines)

    def to_markdown(self, chain: CausalChain = None) -> str:
        """
        Convert causal chain to markdown report.

        Args:
            chain: Specific chain to convert (or latest if None)

        Returns:
            Markdown formatted report
        """
        if chain is None:
            chain = self.chains[-1] if self.chains else None

        if not chain:
            return "# No causal chains to report"

        lines = [
            f"# Causal Chain Analysis: {chain.issue_type}",
            "",
            f"**Issue ID:** {chain.issue_id}",
            f"**Location:** {chain.file_path}:{chain.line_number}",
            f"**Description:** {chain.description}",
            f"**Generated:** {chain.generated_at}",
            "",
            "## 5-Whys Analysis",
            "",
        ]

        for node in chain.chain:
            lines.extend([
                f"### Why {node.level}: {node.question}",
                "",
                f"**Answer:** {node.answer}",
                "",
                f"**Evidence:** {node.evidence}",
                "",
                f"**Confidence:** {node.confidence:.0%}",
                "",
            ])

        lines.extend([
            "## Root Cause",
            "",
            f"{chain.root_cause}",
            "",
            "## Recommended Fix",
            "",
            f"{chain.fix_recommendation}",
            "",
            f"**Priority:** {chain.fix_priority}",
            "",
            "## Causal Diagram",
            "",
            self.to_mermaid(chain),
        ])

        return '\n'.join(lines)

    def analyze_report(self, report_path: str) -> List[CausalChain]:
        """
        Analyze all issues in a bug finder report.

        Args:
            report_path: Path to JSON report from run_workflow.py

        Returns:
            List of CausalChain objects
        """
        with open(report_path, 'r', encoding='utf-8') as f:
            report = json.load(f)

        chains = []
        stages = report.get('stages', {})

        for stage_name, stage_data in stages.items():
            if not isinstance(stage_data, dict):
                continue

            issues = stage_data.get('issues', [])
            if not isinstance(issues, list):
                continue

            for issue in issues:
                issue_type = issue.get('type', 'unknown')
                description = issue.get('description', 'Issue detected')
                line = issue.get('line', 0)

                chain = self.analyze_issue(
                    issue_type=issue_type,
                    description=description,
                    file_path=report.get('target', 'unknown.py'),
                    line_number=line,
                )
                chains.append(chain)

        return chains


def main():
    parser = argparse.ArgumentParser(
        description='Generate causal reasoning chains for bugs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze single issue
  python3 causal_chain.py --issue "God class" --type god_class --file script.py --line 10

  # Analyze full report
  python3 causal_chain.py --report bug_finder_report.json --output causal_analysis.md

  # Generate mermaid diagram
  python3 causal_chain.py --report report.json --mermaid --output diagram.md

  # Custom why questions
  python3 causal_chain.py --issue "Long method" --type long_method --why "Why so long?" --why "Why not split?"
        """
    )

    parser.add_argument('--issue', type=str, help='Issue description')
    parser.add_argument('--type', type=str, help='Issue type (god_class, long_method, etc.)')
    parser.add_argument('--file', type=str, help='File path')
    parser.add_argument('--line', type=int, help='Line number')
    parser.add_argument('--context', type=str, help='Code context/snippet')

    parser.add_argument('--report', type=str, help='Analyze full JSON report')
    parser.add_argument('--output', type=str, help='Output file path')

    parser.add_argument('--mermaid', action='store_true', help='Output mermaid diagram')
    parser.add_argument('--why', action='append', dest='custom_whys',
                       help='Custom why question (can be repeated)')

    args = parser.parse_args()

    analyzer = CausalChainAnalyzer()

    # Analyze single issue
    if args.issue and args.type:
        chain = analyzer.analyze_issue(
            issue_type=args.type,
            description=args.issue,
            file_path=args.file or 'unknown.py',
            line_number=args.line or 0,
            code_context=args.context,
            custom_whys=args.custom_whys,
        )

        if args.mermaid:
            output = analyzer.to_mermaid(chain)
        else:
            output = analyzer.to_markdown(chain)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f"✅ Causal chain saved: {args.output}")
        else:
            print(output)

    # Analyze full report
    elif args.report:
        chains = analyzer.analyze_report(args.report)

        print(f"📊 Analyzed {len(chains)} issues")

        if args.output:
            # Generate combined report
            output_lines = [
                "# Causal Chain Analysis Report",
                "",
                f"**Generated:** {datetime.now().isoformat()}",
                f"**Source:** {args.report}",
                "",
                f"**Issues Analyzed:** {len(chains)}",
                "",
            ]

            for chain in chains:
                output_lines.append(analyzer.to_markdown(chain))
                output_lines.append("\n---\n")

            with open(args.output, 'w', encoding='utf-8') as f:
                f.write('\n'.join(output_lines))
            print(f"📄 Report saved: {args.output}")

        # Generate mermaid diagram for first issue
        if args.mermaid and chains:
            mermaid_output = analyzer.to_mermaid(chains[0])
            mermaid_file = args.output.replace('.md', '_diagram.md') if args.output else 'causal_diagram.md'
            with open(mermaid_file, 'w') as f:
                f.write(mermaid_output)
            print(f"📊 Diagram saved: {mermaid_file}")


if __name__ == '__main__':
    main()
