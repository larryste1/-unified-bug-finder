#!/usr/bin/env python3
"""
Deterministic Python Code Analyzer

Replaces AI enhancement with deterministic AST analysis.
Fast, reliable, no external API calls needed.

Usage:
    python3 deterministic_analyzer.py file.py --output report.json
"""

import ast
import json
import sys
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict


class DeterministicAnalyzer:
    """Deterministic code analyzer using AST + rules."""
    
    def __init__(self):
        self.issues = []
        self.patterns = defaultdict(int)
        self.stats = {}
    
    def analyze(self, file_path: str) -> Dict[str, Any]:
        """Analyze a Python file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
        
        lines = source.splitlines()
        self.stats = {
            'total_lines': len(lines),
            'code_lines': sum(1 for l in lines if l.strip() and not l.strip().startswith('#')),
            'comment_lines': sum(1 for l in lines if l.strip().startswith('#')),
            'blank_lines': sum(1 for l in lines if not l.strip()),
        }
        
        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            return {'error': f'Syntax error: {e}', 'issues': [], 'stats': self.stats}
        
        # Analyze AST
        self._analyze_tree(tree, source)
        
        # Generate recommendations
        recommendations = self._generate_recommendations()
        
        return {
            'file': file_path,
            'issues': self.issues,
            'patterns': dict(self.patterns),
            'stats': self.stats,
            'recommendations': recommendations
        }
    
    def _analyze_tree(self, tree: ast.AST, source: str):
        """Walk AST and analyze."""
        classes = []
        functions = []
        imports = defaultdict(list)
        
        for node in ast.walk(tree):
            # Classes
            if isinstance(node, ast.ClassDef):
                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                classes.append({
                    'name': node.name,
                    'line': node.lineno,
                    'methods': len(methods),
                    'node': node
                })
                
                # God class detection (>20 methods)
                if len(methods) > 20:
                    self.issues.append({
                        'type': 'god_class',
                        'severity': 'high',
                        'line': node.lineno,
                        'name': node.name,
                        'description': f'Class {node.name} has {len(methods)} methods (>20)',
                        'suggestion': 'Split into smaller focused classes'
                    })
                
                # Check for missing docstring
                if not ast.get_docstring(node):
                    self.issues.append({
                        'type': 'missing_docstring',
                        'severity': 'low',
                        'line': node.lineno,
                        'name': node.name,
                        'description': f'Class {node.name} has no docstring',
                        'suggestion': 'Add docstring'
                    })
            
            # Functions
            elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                # Skip methods (they're counted with classes)
                is_method = False
                for cls in classes:
                    if cls['node'] in ast.walk(tree):
                        if node in cls['node'].body:
                            is_method = True
                            break
                
                if not is_method:
                    functions.append({
                        'name': node.name,
                        'line': node.lineno,
                        'node': node
                    })
                
                # Long function detection (>50 lines)
                if hasattr(node, 'end_lineno'):
                    func_lines = node.end_lineno - node.lineno
                    if func_lines > 50:
                        self.issues.append({
                            'type': 'long_function',
                            'severity': 'medium',
                            'line': node.lineno,
                            'name': node.name,
                            'description': f'Function {node.name} is {func_lines} lines (>50)',
                            'suggestion': 'Split into smaller functions'
                        })
                
                # Missing docstring
                if not ast.get_docstring(node):
                    self.issues.append({
                        'type': 'missing_docstring',
                        'severity': 'low',
                        'line': node.lineno,
                        'name': node.name,
                        'description': f'Function {node.name} has no docstring',
                        'suggestion': 'Add docstring'
                    })
                
                # High complexity
                complexity = self._calculate_complexity(node)
                if complexity > 10:
                    self.issues.append({
                        'type': 'high_complexity',
                        'severity': 'medium',
                        'line': node.lineno,
                        'name': node.name,
                        'description': f'Function {node.name} has high complexity ({complexity})',
                        'suggestion': 'Reduce complexity by extracting methods'
                    })
            
            # Imports
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imports[alias.name].append(node.lineno)
            
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports[node.module].append(node.lineno)
            
            # Security patterns
            elif isinstance(node, ast.Call):
                self._check_security_patterns(node)
        
        # Check for duplicate imports
        for module, lines_list in imports.items():
            if len(lines_list) > 1:
                self.issues.append({
                    'type': 'duplicate_import',
                    'severity': 'low',
                    'line': lines_list[0],
                    'name': module,
                    'description': f'Module {module} imported {len(lines_list)} times (lines {lines_list})',
                    'suggestion': 'Consolidate imports'
                })
        
        # Update stats
        self.stats['classes'] = len(classes)
        self.stats['functions'] = len(functions)
    
    def _check_security_patterns(self, node: ast.Call):
        """Check for dangerous function calls."""
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            
            # Dangerous functions
            if func_name in ['eval', 'exec', 'compile']:
                self.issues.append({
                    'type': 'dangerous_function',
                    'severity': 'high',
                    'line': node.lineno,
                    'name': func_name,
                    'description': f'Use of dangerous function: {func_name}',
                    'suggestion': 'Avoid eval/exec/compile, use safer alternatives'
                })
                self.patterns['dangerous_functions'] += 1
            
            # SQL execution
            if func_name == 'execute':
                self.patterns['sql_execution'] += 1
        
        # Check for subprocess/os.system
        if isinstance(node.func, ast.Attribute):
            if node.func.attr in ['system', 'popen', 'call']:
                self.patterns['shell_commands'] += 1
    
    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity."""
        complexity = 1
        
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler,
                                 ast.With, ast.Assert, ast.comprehension)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        
        return complexity
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on issues."""
        recommendations = []
        
        high_count = sum(1 for i in self.issues if i.get('severity') == 'high')
        medium_count = sum(1 for i in self.issues if i.get('severity') == 'medium')
        
        if high_count > 0:
            recommendations.append(f'Fix {high_count} high-severity issues immediately')
        
        if medium_count > 5:
            recommendations.append(f'Review {medium_count} medium-severity issues')
        
        if self.stats.get('total_lines', 0) > 1000:
            recommendations.append('Consider splitting large file')
        
        if self.patterns.get('dangerous_functions', 0) > 0:
            recommendations.append(f'Review {self.patterns["dangerous_functions"]} dangerous function calls')
        
        return recommendations


def print_summary(result: Dict[str, Any]):
    """Print analysis summary."""
    print("="*60)
    print(f"📊 Deterministic Analysis: {Path(result['file']).name}")
    print("="*60)
    
    if 'error' in result:
        print(f"\n❌ Error: {result['error']}")
        return
    
    stats = result.get('stats', {})
    print(f"\n📈 File Statistics:")
    print(f"  Total lines:     {stats.get('total_lines', 'N/A')}")
    print(f"  Code lines:      {stats.get('code_lines', 'N/A')}")
    print(f"  Comment lines:   {stats.get('comment_lines', 'N/A')}")
    print(f"  Blank lines:     {stats.get('blank_lines', 'N/A')}")
    print(f"  Classes:         {stats.get('classes', 'N/A')}")
    print(f"  Functions:       {stats.get('functions', 'N/A')}")
    
    issues = result.get('issues', [])
    print(f"\n🐛 Issues Found: {len(issues)}")
    
    if issues:
        # Sort by severity
        severity_order = {'high': 0, 'medium': 1, 'low': 2}
        issues_sorted = sorted(issues, key=lambda x: severity_order.get(x.get('severity', 'low'), 3))
        
        print("\nTop Issues:")
        for i, issue in enumerate(issues_sorted[:10]):
            print(f"  Line {issue.get('line', '?')}: [{issue.get('severity', '?')}] {issue.get('description', '?')[:60]}")
    
    recommendations = result.get('recommendations', [])
    if recommendations:
        print(f"\n💡 Recommendations:")
        for rec in recommendations:
            print(f"  • {rec}")
    
    print("\n" + "="*60)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Deterministic Python Code Analyzer')
    parser.add_argument('file', help='Python file to analyze')
    parser.add_argument('--output', '-o', help='Output JSON file')
    
    args = parser.parse_args()
    
    analyzer = DeterministicAnalyzer()
    result = analyzer.analyze(args.file)
    
    # Print summary
    print_summary(result)
    
    # Save output
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"💾 Report saved: {args.output}")
    
    # Exit code
    sys.exit(0 if not result.get('issues') else 1)


if __name__ == '__main__':
    main()
