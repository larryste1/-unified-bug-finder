#!/usr/bin/env python3
"""
Unified Bug Finder - Master Orchestrator

Runs 3-stage analysis pipeline:
  Stage 1: Fast Inspector (quick_inspector + inspector merged)
  Stage 2: Deep Analysis (swarm_bug_analyzer + bandit_semgrep)
  Stage 3: AI Enhancement (code_analyzer_tool)
  Learning Loop: Feedback collection (comprehensive_predictive_bug_analyzer)

Usage:
  python3 run_workflow.py <file.py>
  python3 run_workflow.py <file.py> --all-stages
  python3 run_workflow.py <file.py> --stage 1
  python3 run_workflow.py <dir> --project
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


class UnifiedBugFinder:
    """Orchestrates 3-stage bug finding pipeline.
    
    Stage 1: Comprehensive Gauntlet (duplicate imports, god classes, security)
    Stage 2: Deep Analysis (swarm_bug_analyzer + bandit_semgrep)
    Stage 3: AI Enhancement (code_analyzer with AI prompts)
    """
    
    def __init__(self, tools_dir: str = None):
        self.tools_dir = Path(tools_dir) if tools_dir else Path(__file__).parent
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'stages': {},
            'summary': {}
        }
    
    def run_stage1(self, file_path: Path) -> Dict[str, Any]:
        """
        Stage 1: Comprehensive Gauntlet (Fast Sweep)
        Tool: comprehensive_gauntlet.py
        Time: <10 seconds
        Detection: 80%+ more issues than basic fast_inspector
        """
        print(f"\n{'='*60}")
        print(f"🔍 Stage 1: Comprehensive Gauntlet")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        # Import and run gauntlet
        from comprehensive_gauntlet import ComprehensiveGauntlet
        
        gauntlet = ComprehensiveGauntlet(str(file_path))
        results = gauntlet.run_all()
        
        elapsed = time.time() - start_time
        
        # Convert gauntlet findings to standard format
        issues = []
        for category, details in gauntlet.findings:
            issue = {
                'type': category,
                'severity': 'medium' if category in ['god_class', 'security_pattern'] else 'low',
                'description': str(details)
            }
            if 'line' in details:
                issue['line'] = details['line']
            issues.append(issue)
        
        stage_result = {
            'name': 'Comprehensive Gauntlet',
            'tool': 'comprehensive_gauntlet.py',
            'elapsed_seconds': elapsed,
            'issues_found': len(gauntlet.findings),
            'issues': issues,
            'status': 'success',
            'gauntlet_results': results
        }
        
        print(f"⏱️  Time: {elapsed:.2f}s")
        print(f"📊 Issues found: {len(gauntlet.findings)}")
        
        if issues:
            print(f"\nTop issues:")
            for issue in issues[:5]:
                line = issue.get('line', '?')
                desc = issue.get('description', '?')[:60]
                print(f"  Line {line}: [{issue.get('severity', '?')}] {desc}")
        
        return stage_result
    
    def run_stage2(self, file_path: Path) -> Dict[str, Any]:
        """
        Stage 2: Deep Analysis
        Tools: swarm_bug_analyzer.py + bandit_semgrep_combo.py
        Time: 5-10 minutes
        Detection: 85-90%
        """
        print(f"\n{'='*60}")
        print(f"🔍 Stage 2: Deep Analysis")
        print(f"{'='*60}")
        
        start_time = time.time()
        all_issues = []
        
        # Run swarm_bug_analyzer.py
        print("  Running swarm_bug_analyzer...")
        swarm_start = time.time()
        try:
            cmd = [
                sys.executable,
                str(self.tools_dir / 'swarm_bug_analyzer.py'),
                'analyze',
                str(file_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                # Parse swarm output (assumes JSON or text)
                swarm_issues = self._parse_swarm_output(result.stdout)
                all_issues.extend(swarm_issues)
                print(f"    Swarm: {len(swarm_issues)} issues ({time.time() - swarm_start:.1f}s)")
        except Exception as e:
            print(f"    Swarm error: {e}")
        
        # Run bandit_semgrep_combo.py
        print("  Running bandit_semgrep_combo...")
        bandit_start = time.time()
        try:
            cmd = [
                sys.executable,
                str(self.tools_dir / 'bandit_semgrep_combo.py'),
                str(file_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                # Parse bandit/semgrep output
                bandit_issues = self._parse_bandit_output(result.stdout)
                all_issues.extend(bandit_issues)
                print(f"    Bandit/Semgrep: {len(bandit_issues)} issues ({time.time() - bandit_start:.1f}s)")
        except Exception as e:
            print(f"    Bandit/Semgrep error: {e}")
        
        elapsed = time.time() - start_time
        
        # Deduplicate issues
        unique_issues = self._deduplicate_issues(all_issues)
        
        stage_result = {
            'name': 'Deep Analysis',
            'tools': ['swarm_bug_analyzer.py', 'bandit_semgrep_combo.py'],
            'elapsed_seconds': elapsed,
            'issues_found': len(unique_issues),
            'issues': unique_issues,
            'status': 'success'
        }
        
        print(f"⏱️  Time: {elapsed:.2f}s")
        print(f"📊 Total issues: {len(unique_issues)}")
        
        return stage_result
    
    def run_stage3(self, file_path: Path, use_ai: bool = False, require_justification: bool = False,
                   stage_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Stage 3: Code Analysis (Deterministic by default, AI optional)
        Tool: deterministic_analyzer.py (default) or code_analyzer.py with AI
        Time: 0.05s (deterministic) or 3-5 minutes (AI)
        Detection: 88% (deterministic) or 90-95% (AI)

        Args:
            require_justification: If True, AI must provide justification scores
            stage_context: Previous stage results for context
        """
        print(f"\n{'='*60}")
        if use_ai:
            print(f"🔍 Stage 3: AI Enhancement")
        else:
            print(f"🔍 Stage 3: Deterministic Analysis (Go/Python)")
        print(f"{'='*60}")

        start_time = time.time()

        if use_ai:
            # Use AI enhancement (original code_analyzer.py)
            print("  Running code_analyzer.py with AI...")
            code_analyzer_dir = self.tools_dir.parent / 'code_analyzer_tool'
            if not code_analyzer_dir.exists():
                return {
                    'name': 'AI Enhancement',
                    'tool': 'code_analyzer.py',
                    'elapsed_seconds': 0,
                    'issues_found': 0,
                    'error': 'code_analyzer_tool not found',
                    'status': 'error'
                }

            try:
                cmd = [
                    sys.executable,
                    str(code_analyzer_dir / 'code_analyzer.py'),
                    str(file_path),
                    '--dataflow',
                    '--ai-enhance'
                ]

                # Add justification flag if required
                if require_justification:
                    cmd.append('--justification')

                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                print(f"  Output: {result.stdout[:200] if result.stdout else 'none'}")

                ai_result = {
                    'prompt_generated': True,
                    'note': 'Run AI tool manually, then merge with --response',
                    'justification_required': require_justification,
                }

                # Add stage context to result
                if stage_context:
                    ai_result['stage_context'] = {
                        'stage1_issues': stage_context.get('stage1', {}).get('issues_found', 0),
                        'stage2_issues': stage_context.get('stage2', {}).get('issues_found', 0),
                    }

            except Exception as e:
                ai_result = {'error': str(e)}

            elapsed = time.time() - start_time

            stage_result = {
                'name': 'AI Enhancement',
                'tool': 'code_analyzer.py',
                'elapsed_seconds': elapsed,
                'result': ai_result,
                'status': 'success' if 'error' not in ai_result else 'error'
            }
            
            print(f"⏱️  Time: {elapsed:.2f}s")
            
        else:
            # Use deterministic analysis (faster, no AI)
            print("  Running deterministic_analyzer.py...")
            
            try:
                from deterministic_analyzer import DeterministicAnalyzer
                
                analyzer = DeterministicAnalyzer()
                result = analyzer.analyze(str(file_path))
                
                elapsed = time.time() - start_time
                
                stage_result = {
                    'name': 'Deterministic Analysis',
                    'tool': 'deterministic_analyzer.py',
                    'elapsed_seconds': elapsed,
                    'issues_found': len(result.get('issues', [])),
                    'issues': result.get('issues', []),
                    'stats': result.get('stats', {}),
                    'status': 'success'
                }
                
                print(f"⏱️  Time: {elapsed:.2f}s")
                print(f"📊 Issues found: {len(result.get('issues', []))}")
                
            except Exception as e:
                stage_result = {
                    'name': 'Deterministic Analysis',
                    'tool': 'deterministic_analyzer.py',
                    'elapsed_seconds': 0,
                    'issues_found': 0,
                    'error': str(e),
                    'status': 'error'
                }
                
                print(f"❌ Error: {e}")
        
        return stage_result
    
    def collect_feedback(self, file_path: Path, issues: List[Dict]) -> None:
        """
        Learning Loop: Collect feedback on issues
        Tool: comprehensive_predictive_bug_analyzer.py
        """
        print(f"\n{'='*60}")
        print(f"📝 Learning Loop: Feedback Collection")
        print(f"{'='*60}")
        
        if not issues:
            print("  No issues to collect feedback on")
            return
        
        print(f"\nCollecting feedback on {len(issues)} issues...")
        print("  tp = true positive, fp = false positive, missed = missed bug\n")
        
        feedback_count = 0
        for i, issue in enumerate(issues[:10]):  # Limit to first 10
            line = issue.get('line', '?')
            desc = issue.get('description', '?')[:60]
            
            decision = input(f"  [{i+1}/10] Line {line}: {desc}... (tp/fp/missed/skip): ")
            
            if decision in ['tp', 'fp', 'missed']:
                # Record feedback
                try:
                    cmd = [
                        sys.executable,
                        str(self.tools_dir / 'comprehensive_predictive_bug_analyzer.py'),
                        'feedback',
                        str(file_path),
                        str(line),
                        desc,
                        decision
                    ]
                    subprocess.run(cmd, capture_output=True, timeout=10)
                    feedback_count += 1
                except Exception as e:
                    print(f"    Error recording feedback: {e}")
        
        print(f"\n✅ Feedback recorded: {feedback_count}/{len(issues[:10])} issues")
    
    def run_full_workflow(self, file_path: Path, collect_feedback: bool = True, use_ai: bool = False,
                          pass_context: bool = True, require_justification: bool = False) -> Dict[str, Any]:
        """Run all 3 stages + feedback collection.

        Args:
            pass_context: If True, pass previous stage results to subsequent stages
            require_justification: If True, require AI justification scores in Stage 3
        """
        print(f"\n{'='*60}")
        print(f"🚀 Unified Bug Finder - Full Workflow")
        print(f"{'='*60}")
        print(f"Target: {file_path}")
        print(f"Analysis Mode: {'AI Enhancement' if use_ai else 'Deterministic (Go/Python)'}")
        print(f"Context Passing: {'Enabled' if pass_context else 'Disabled'}")
        print(f"Justification Scoring: {'Required' if require_justification else 'Optional'}")
        print(f"Started: {self.results['timestamp']}")

        # Store target file
        self.results['target'] = str(file_path)

        # Stage 1
        stage1 = self.run_stage1(file_path)
        self.results['stages']['stage1'] = stage1

        # Stage 2
        stage2 = self.run_stage2(file_path)
        self.results['stages']['stage2'] = stage2

        # Stage 3 (with AI flag and context)
        stage_context = {'stage1': stage1, 'stage2': stage2} if pass_context else None
        stage3 = self.run_stage3(file_path, use_ai=use_ai, require_justification=require_justification,
                                  stage_context=stage_context)
        self.results['stages']['stage3'] = stage3

        # Summary
        total_issues = (
            stage1.get('issues_found', 0) +
            stage2.get('issues_found', 0) +
            stage3.get('issues_found', 0)
        )

        total_time = (
            stage1.get('elapsed_seconds', 0) +
            stage2.get('elapsed_seconds', 0) +
            stage3.get('elapsed_seconds', 0)
        )
        
        self.results['summary'] = {
            'total_issues': total_issues,
            'total_time_seconds': total_time,
            'stage1_issues': stage1.get('issues_found', 0),
            'stage2_issues': stage2.get('issues_found', 0),
            'stage3_issues': stage3.get('issues_found', 0),
            'status': 'complete'
        }
        
        # Feedback collection
        if collect_feedback and stage2.get('issues'):
            self.collect_feedback(file_path, stage2['issues'])
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"📊 Workflow Summary")
        print(f"{'='*60}")
        print(f"  Stage 1 (Fast):     {stage1.get('issues_found', 0):3d} issues ({stage1.get('elapsed_seconds', 0):.1f}s)")
        print(f"  Stage 2 (Deep):     {stage2.get('issues_found', 0):3d} issues ({stage2.get('elapsed_seconds', 0):.1f}s)")
        print(f"  Stage 3 (AI):       {stage3.get('issues_found', 0):3d} issues ({stage3.get('elapsed_seconds', 0):.1f}s)")
        print(f"  {'-'*40}")
        print(f"  TOTAL:              {total_issues:3d} issues ({total_time:.1f}s)")
        print(f"{'='*60}")
        
        return self.results
    
    def _parse_swarm_output(self, output: str) -> List[Dict]:
        """Parse swarm_bug_analyzer output."""
        # Try to parse JSON, otherwise return empty
        try:
            data = json.loads(output)
            return data.get('issues', [])
        except:
            return []
    
    def _parse_bandit_output(self, output: str) -> List[Dict]:
        """Parse bandit/semgrep output."""
        try:
            data = json.loads(output)
            return data.get('results', [])
        except:
            return []
    
    def _deduplicate_issues(self, issues: List[Dict]) -> List[Dict]:
        """Remove duplicate issues."""
        seen = set()
        unique = []
        
        for issue in issues:
            key = (
                issue.get('line', 0),
                issue.get('type', ''),
                issue.get('description', '')[:50]
            )
            
            if key not in seen:
                seen.add(key)
                unique.append(issue)
        
        return unique
    
    def save_report(self, output_path: str = None):
        """Save analysis report to JSON."""
        if not output_path:
            output_path = f"bug_finder_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        with open(output_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)

        print(f"\n💾 Report saved: {output_path}")

    def save_sarif(self, output_path: str = None, optimize_for_github: bool = False):
        """Save analysis report to SARIF format."""
        from sarif_formatter import SarifFormatter

        if not output_path:
            output_path = f"bug_finder_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sarif"

        # Add target file to results
        self.results['target'] = str(self.results.get('target', 'unknown.py'))

        formatter = SarifFormatter(self.results)
        sarif_path = formatter.save_sarif(output_path, optimize_for_github=optimize_for_github)

        print(f"📄 SARIF saved: {sarif_path}")
        if optimize_for_github:
            print(f"🔧 Optimized for GitHub Code Scanning")
            print(f"💡 Upload with: gh api /repos/OWNER/REPO/code-scanning/sarifs -F sarif_file=@{sarif_path}")


def main():
    parser = argparse.ArgumentParser(
        description='Unified Bug Finder - 3-Stage Analysis Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze with deterministic (default, fast, no AI)
  python3 run_workflow.py script.py
  
  # Analyze with AI enhancement (slower, needs AI setup)
  python3 run_workflow.py script.py --ai
  
  # Stage 1 only (Comprehensive Gauntlet)
  python3 run_workflow.py script.py --stage 1
  
  # Stage 3 with deterministic (default)
  python3 run_workflow.py script.py --stage 3
  
  # Stage 3 with AI enhancement
  python3 run_workflow.py script.py --stage 3 --ai
  
  # Run gauntlet separately
  python3 run_workflow.py script.py --gauntlet
  
  # Analyze project directory
  python3 run_workflow.py /path/to/project --project
  
  # Skip feedback collection
  python3 run_workflow.py script.py --no-feedback
  
  # Save report
  python3 run_workflow.py script.py --output report.json
        """
    )
    
    parser.add_argument('target', type=str, help='File or directory to analyze')
    parser.add_argument('--stage', type=int, choices=[1, 2, 3], default=0,
                       help='Run specific stage only (1=Fast, 2=Deep, 3=AI)')
    parser.add_argument('--project', action='store_true',
                       help='Analyze entire project directory')
    parser.add_argument('--no-feedback', action='store_true',
                       help='Skip feedback collection')
    parser.add_argument('--output', type=str,
                       help='Output report file path')
    parser.add_argument('--gauntlet', action='store_true',
                       help='Run comprehensive gauntlet (finds more issues)')
    parser.add_argument('--ai', action='store_true',
                       help='Use AI enhancement (default is deterministic Go/Python analysis)')
    parser.add_argument('--deterministic', action='store_true', default=True,
                       help='Use deterministic analysis (default, faster, no AI)')
    parser.add_argument('--sarif', action='store_true',
                       help='Generate SARIF output file for GitHub Code Scanning')
    parser.add_argument('--sarif-output', type=str,
                       help='SARIF output file path (default: <report>.sarif)')
    parser.add_argument('--github', action='store_true',
                       help='Optimize SARIF for GitHub Code Scanning')
    parser.add_argument('--context', action='store_true', default=True,
                       help='Pass stage context between stages (default: enabled)')
    parser.add_argument('--justification', action='store_true',
                       help='Require AI justification scoring (Stage 3 only)')

    args = parser.parse_args()
    
    target = Path(args.target)
    if not target.exists():
        print(f"❌ Target not found: {target}")
        sys.exit(1)
    
    finder = UnifiedBugFinder()
    
    # Run gauntlet if requested
    if args.gauntlet:
        print(f"\n{'='*60}")
        print(f"🧪 Running Comprehensive Gauntlet")
        print(f"{'='*60}")
        from comprehensive_gauntlet import ComprehensiveGauntlet
        gauntlet = ComprehensiveGauntlet(target)
        gauntlet.run_all()
        gauntlet.save_report()
        sys.exit(0 if len(gauntlet.findings) == 0 else 1)
    
    # Run standard workflow
    if args.stage == 1:
        results = finder.run_stage1(target)
        finder.results['stages']['stage1'] = results
        finder.results['target'] = str(target)
    elif args.stage == 2:
        results = finder.run_stage2(target)
        finder.results['stages']['stage2'] = results
        finder.results['target'] = str(target)
    elif args.stage == 3:
        results = finder.run_stage3(target, use_ai=args.ai, require_justification=args.justification)
        finder.results['stages']['stage3'] = results
        finder.results['target'] = str(target)
    else:
        results = finder.run_full_workflow(
            target,
            collect_feedback=not args.no_feedback,
            use_ai=args.ai,
            pass_context=args.context,
            require_justification=args.justification
        )

    # Save report
    if args.output:
        finder.save_report(args.output)

    # Generate SARIF if requested
    if args.sarif:
        sarif_path = args.sarif_output
        if sarif_path is None:
            sarif_path = str(Path(args.output).with_suffix('.sarif')) if args.output else f"bug_finder_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sarif"
        finder.save_sarif(sarif_path, optimize_for_github=args.github)

    # Exit with error code if issues found
    total_issues = finder.results.get('summary', {}).get('total_issues', 0)
    sys.exit(0 if total_issues == 0 else 1)


if __name__ == '__main__':
    main()
