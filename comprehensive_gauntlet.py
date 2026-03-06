#!/usr/bin/env python3
"""
Comprehensive Gauntlet - Multi-Tool Code Analysis

Runs multiple analysis tools and aggregates findings.
Integrates with unified_bug_finder workflow.

Usage:
    python3 comprehensive_gauntlet.py <file.py>
    python3 comprehensive_gauntlet.py <file.py> --output report.json
"""

import subprocess
import sys
import json
import ast
from pathlib import Path
from typing import Dict, List, Any


class ComprehensiveGauntlet:
    """Run comprehensive analysis using multiple tools."""
    
    def __init__(self, target_file: str):
        self.target = Path(target_file)
        self.findings = []
        self.summary = {}
    
    def run_fast_inspector(self) -> Dict:
        """Run fast_inspector.py static analysis."""
        result = subprocess.run(
            ['python3', 'fast_inspector.py', str(self.target), '--scan', '--output', 'json'],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            issues = data.get('issues', [])
            self.findings.extend([('fast_inspector', i) for i in issues])
            return {'issues': len(issues), 'details': issues}
        return {'error': result.stderr}
    
    def run_code_analyzer(self) -> Dict:
        """Run code_analyzer.py for pattern extraction."""
        result = subprocess.run(
            ['python3', 'code_analyzer.py', str(self.target), '--dataflow'],
            capture_output=True, text=True
        )
        patterns_file = str(self.target).replace('.py', '_patterns.json')
        if Path(patterns_file).exists():
            with open(patterns_file) as f:
                data = json.load(f)
            return {
                'units': data.get('summary', {}).get('total_units', 0),
                'data_flows': data.get('dataflow_summary', {}).get('total_data_flows', 0),
                'taint_sources': data.get('dataflow_summary', {}).get('units_with_taint', 0)
            }
        return {'error': 'Patterns file not generated'}
    
    def check_duplicate_imports(self) -> Dict:
        """Check for duplicate imports."""
        with open(self.target) as f:
            lines = f.readlines()
        
        imports = {}
        for i, line in enumerate(lines, 1):
            if line.strip().startswith('import '):
                module = line.strip().split()[1].split('.')[0]
                if module in imports:
                    imports[module].append(i)
                else:
                    imports[module] = [i]
        
        duplicates = {k: v for k, v in imports.items() if len(v) > 1}
        if duplicates:
            for module, lines_list in duplicates.items():
                self.findings.append(('duplicate_import', {'module': module, 'lines': lines_list}))
        return {'duplicates': len(duplicates), 'details': duplicates}
    
    def check_long_methods(self, threshold: int = 50) -> Dict:
        """Check for long methods."""
        with open(self.target) as f:
            tree = ast.parse(f.read())
        
        long_methods = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = (node.end_lineno - node.lineno) if hasattr(node, 'end_lineno') else 0
                if length > threshold:
                    long_methods.append({'name': node.name, 'lines': length, 'line': node.lineno})
                    self.findings.append(('long_method', {'name': node.name, 'lines': length, 'line': node.lineno}))
        
        return {'count': len(long_methods), 'details': long_methods}
    
    def check_god_classes(self, threshold: int = 20) -> Dict:
        """Check for god classes."""
        with open(self.target) as f:
            tree = ast.parse(f.read())
        
        god_classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                if len(methods) > threshold:
                    god_classes.append({'name': node.name, 'methods': len(methods), 'line': node.lineno})
                    self.findings.append(('god_class', {'name': node.name, 'methods': len(methods), 'line': node.lineno}))
        
        return {'count': len(god_classes), 'details': god_classes}
    
    def check_security_patterns(self) -> Dict:
        """Check for dangerous security patterns."""
        dangerous_patterns = {
            'eval_exec': ['eval', 'exec', 'compile'],
            'pickle': ['pickle'],
            'shell': ['os.system', 'subprocess'],
            'sql_injection': ['execute'],
        }
        
        with open(self.target) as f:
            content = f.read()
        
        findings = {}
        for pattern_name, keywords in dangerous_patterns.items():
            for keyword in keywords:
                count = content.count(keyword)
                if count > 0:
                    findings[f'{pattern_name}_{keyword}'] = count
                    self.findings.append(('security_pattern', {'type': pattern_name, 'keyword': keyword, 'count': count}))
        
        return findings
    
    def run_all(self) -> Dict:
        """Run all gauntlet tests."""
        print(f"🧪 Running Comprehensive Gauntlet on {self.target}")
        print("="*60)
        
        results = {}
        
        # Test 1: Fast Inspector
        print("Test 1: Fast Inspector...")
        results['fast_inspector'] = self.run_fast_inspector()
        print(f"  ✅ {results['fast_inspector'].get('issues', 0)} issues")
        
        # Test 2: Code Analyzer
        print("Test 2: Code Analyzer...")
        results['code_analyzer'] = self.run_code_analyzer()
        print(f"  ✅ Units: {results['code_analyzer'].get('units', 0)}")
        
        # Test 3: Duplicate Imports
        print("Test 3: Duplicate Imports...")
        results['duplicate_imports'] = self.check_duplicate_imports()
        print(f"  {'⚠️' if results['duplicate_imports'].get('duplicates', 0) > 0 else '✅'} {results['duplicate_imports'].get('duplicates', 0)} duplicates")
        
        # Test 4: Long Methods
        print("Test 4: Long Methods...")
        results['long_methods'] = self.check_long_methods()
        print(f"  {'⚠️' if results['long_methods'].get('count', 0) > 0 else '✅'} {results['long_methods'].get('count', 0)} long methods")
        
        # Test 5: God Classes
        print("Test 5: God Classes...")
        results['god_classes'] = self.check_god_classes()
        print(f"  {'🔴' if results['god_classes'].get('count', 0) > 0 else '✅'} {results['god_classes'].get('count', 0)} god classes")
        
        # Test 6: Security Patterns
        print("Test 6: Security Patterns...")
        results['security_patterns'] = self.check_security_patterns()
        print(f"  {'⚠️' if results['security_patterns'] else '✅'} {len(results['security_patterns'])} patterns")
        
        # Summary
        self.summary = {
            'total_findings': len(self.findings),
            'by_category': {}
        }
        for category, _ in self.findings:
            self.summary['by_category'][category] = self.summary['by_category'].get(category, 0) + 1
        
        print("="*60)
        print(f"📊 Total Findings: {len(self.findings)}")
        
        return results
    
    def save_report(self, output_file: str = None):
        """Save findings to JSON report."""
        if not output_file:
            output_file = f"gauntlet_report_{self.target.stem}.json"
        
        report = {
            'target': str(self.target),
            'summary': self.summary,
            'findings': [
                {'category': cat, 'details': details}
                for cat, details in self.findings
            ]
        }
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"💾 Report saved: {output_file}")
        return output_file


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 comprehensive_gauntlet.py <file.py> [--output report.json]")
        sys.exit(1)
    
    target = sys.argv[1]
    output_file = None
    if '--output' in sys.argv:
        idx = sys.argv.index('--output')
        if idx + 1 < len(sys.argv):
            output_file = sys.argv[idx + 1]
    
    gauntlet = ComprehensiveGauntlet(target)
    gauntlet.run_all()
    gauntlet.save_report(output_file)
    
    # Exit with error code if findings
    sys.exit(0 if len(gauntlet.findings) == 0 else 1)


if __name__ == '__main__':
    main()
