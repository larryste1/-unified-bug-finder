#!/usr/bin/env python3
"""
Code Analyzer - Deterministic Code Analysis (Replaces AI Enhancement)

Uses Go-based analyzer for fast, deterministic code analysis.
No AI API calls needed - pure AST analysis.

Usage:
    python3 code_analyzer_deterministic.py file.py --output report.json
"""

import subprocess
import sys
import json
import os
from pathlib import Path
from typing import Dict, List, Any


class DeterministicCodeAnalyzer:
    """Analyzes code using deterministic rules (no AI)."""
    
    def __init__(self, go_binary: str = None):
        """Initialize analyzer.
        
        Args:
            go_binary: Path to compiled Go analyzer binary
        """
        self.go_binary = go_binary
        self.go_source = Path(__file__).parent / 'go_analyzer' / 'main.go'
        self._ensure_binary()
    
    def _ensure_binary(self):
        """Ensure Go binary exists, compile if needed."""
        if self.go_binary is None:
            self.go_binary = Path(__file__).parent / 'go_analyzer' / 'go_analyzer'
        
        # Check if binary exists
        if not Path(self.go_binary).exists():
            print(f"⚠️  Go binary not found, compiling...")
            self._compile_go()
    
    def _compile_go(self):
        """Compile Go analyzer."""
        try:
            go_source = self.go_source
            if not go_source.exists():
                raise FileNotFoundError(f"Go source not found: {go_source}")
            
            # Compile
            result = subprocess.run(
                ['go', 'build', '-o', str(self.go_binary), str(go_source)],
                capture_output=True,
                text=True,
                cwd=str(go_source.parent)
            )
            
            if result.returncode != 0:
                print(f"⚠️  Go compilation failed: {result.stderr}")
                print("  Falling back to Python analysis...")
                self.go_binary = None
            else:
                print(f"✅ Go analyzer compiled: {self.go_binary}")
                
        except FileNotFoundError:
            print("⚠️  Go not installed, using Python fallback...")
            self.go_binary = None
        except Exception as e:
            print(f"⚠️  Error compiling Go: {e}")
            print("  Using Python fallback...")
            self.go_binary = None
    
    def analyze(self, file_path: str, output_file: str = None) -> Dict[str, Any]:
        """Analyze a file.
        
        Args:
            file_path: Path to file to analyze
            output_file: Optional output JSON file
            
        Returns:
            Analysis results dict
        """
        if self.go_binary and Path(self.go_binary).exists():
            return self._analyze_with_go(file_path, output_file)
        else:
            return self._analyze_with_python(file_path, output_file)
    
    def _analyze_with_go(self, file_path: str, output_file: str = None) -> Dict:
        """Analyze using Go binary."""
        cmd = [str(self.go_binary), file_path]
        
        if output_file:
            cmd.extend(['--output', output_file])
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # Parse output
        if output_file and Path(output_file).exists():
            with open(output_file) as f:
                return json.load(f)
        else:
            # Return basic result from stdout
            return {
                'file': file_path,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
    
    def _analyze_with_python(self, file_path: str, output_file: str = None) -> Dict:
        """Fallback Python analysis."""
        # PythonCodeAnalyzer is defined below in this file
        analyzer = PythonCodeAnalyzer()
        result = analyzer.analyze(file_path)
        
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(result, f, indent=2)
        
        return result


class PythonCodeAnalyzer:
    """Pure Python code analyzer (fallback when Go not available)."""
    
    def analyze(self, file_path: str) -> Dict[str, Any]:
        """Analyze a Python file."""
        import ast
        
        with open(file_path) as f:
            source = f.read()
        
        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            return {
                'file': file_path,
                'error': f'Syntax error: {e}',
                'issues': [],
                'stats': {}
            }
        
        lines = source.splitlines()
        issues = []
        stats = {
            'total_lines': len(lines),
            'code_lines': sum(1 for l in lines if l.strip() and not l.strip().startswith('#')),
            'comment_lines': sum(1 for l in lines if l.strip().startswith('#')),
            'blank_lines': sum(1 for l in lines if not l.strip()),
            'functions': 0,
            'classes': 0,
            'methods': 0
        }
        
        # Analyze AST
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                stats['functions'] += 1
                
                # Check for long functions
                if hasattr(node, 'end_lineno'):
                    func_lines = node.end_lineno - node.lineno
                    if func_lines > 50:
                        issues.append({
                            'type': 'long_function',
                            'severity': 'medium',
                            'line': node.lineno,
                            'description': f'Function {node.name} is {func_lines} lines (>50)',
                            'suggestion': 'Split into smaller functions'
                        })
                
                # Check for missing docstring
                if not ast.get_docstring(node):
                    issues.append({
                        'type': 'missing_docstring',
                        'severity': 'low',
                        'line': node.lineno,
                        'description': f'Function {node.name} has no docstring',
                        'suggestion': 'Add docstring'
                    })
            
            elif isinstance(node, ast.ClassDef):
                stats['classes'] += 1
                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                stats['methods'] += len(methods)
                
                # Check for god class
                if len(methods) > 20:
                    issues.append({
                        'type': 'god_class',
                        'severity': 'high',
                        'line': node.lineno,
                        'description': f'Class {node.name} has {len(methods)} methods (>20)',
                        'suggestion': 'Split into smaller focused classes'
                    })
        
        # Generate recommendations
        recommendations = []
        high_count = sum(1 for i in issues if i.get('severity') == 'high')
        if high_count > 0:
            recommendations.append(f'Fix {high_count} high-severity issues immediately')
        
        if stats['total_lines'] > 1000:
            recommendations.append('Consider splitting large file')
        
        return {
            'file': file_path,
            'issues': issues,
            'stats': stats,
            'recommendations': recommendations
        }


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Deterministic Code Analyzer')
    parser.add_argument('file', help='File to analyze')
    parser.add_argument('--output', '-o', help='Output JSON file')
    parser.add_argument('--use-go', action='store_true', help='Force use of Go analyzer')
    
    args = parser.parse_args()
    
    print("="*60)
    print("🔍 Deterministic Code Analysis")
    print("="*60)
    
    analyzer = DeterministicCodeAnalyzer()
    result = analyzer.analyze(args.file, args.output)
    
    # Print summary
    if 'stats' in result:
        stats = result['stats']
        print(f"\n📈 File Statistics:")
        print(f"  Total lines:   {stats.get('total_lines', 'N/A')}")
        print(f"  Code lines:    {stats.get('code_lines', 'N/A')}")
        print(f"  Comment lines: {stats.get('comment_lines', 'N/A')}")
        print(f"  Blank lines:   {stats.get('blank_lines', 'N/A')}")
        print(f"  Functions:     {stats.get('functions', 'N/A')}")
        print(f"  Classes:       {stats.get('classes', 'N/A')}")
    
    if 'issues' in result:
        issues = result['issues']
        print(f"\n🐛 Issues Found: {len(issues)}")
        
        if issues:
            # Sort by severity
            severity_order = {'high': 0, 'medium': 1, 'low': 2}
            issues.sort(key=lambda x: severity_order.get(x.get('severity', 'low'), 3))
            
            print("\nTop Issues:")
            for i, issue in enumerate(issues[:5]):
                print(f"  Line {issue.get('line', '?')}: [{issue.get('severity', '?')}] {issue.get('description', '?')[:60]}")
    
    if 'recommendations' in result and result['recommendations']:
        print(f"\n💡 Recommendations:")
        for rec in result['recommendations']:
            print(f"  • {rec}")
    
    if args.output:
        print(f"\n💾 Report saved: {args.output}")
    
    print("\n" + "="*60)
    
    # Exit with error if issues found
    sys.exit(0 if not result.get('issues') else 1)


if __name__ == '__main__':
    main()
