#!/usr/bin/env python3
"""
Fast Inspector - Unified Variable Inspection Tool

Merges: quick_inspector.py + inspector.py
Time: <1 second per inspection
Use Case: Stage 1 fast scanning
"""

import argparse
import ast
import bdb
import json
import os
import runpy
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import re


# =============================================================================
# PART 1: Static Inspector (from quick_inspector.py)
# =============================================================================

class StaticInspector:
    """Fast static analysis of Python code."""
    
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.source = self.file_path.read_text(encoding='utf-8')
        self.lines = self.source.splitlines()
        self.tree = ast.parse(self.source)
    
    def get_variables_at_line(self, target_line: int) -> Dict[str, Any]:
        """Get all variables defined before target line."""
        variables = {}
        
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.lineno < target_line:
                        variables[target.id] = {
                            'line': target.lineno,
                            'type': 'variable'
                        }
            elif isinstance(node, ast.FunctionDef):
                if node.lineno < target_line:
                    variables[node.name] = {
                        'line': node.lineno,
                        'type': 'function'
                    }
            elif isinstance(node, ast.ClassDef):
                if node.lineno < target_line:
                    variables[node.name] = {
                        'line': node.lineno,
                        'type': 'class'
                    }
        
        return variables
    
    def find_issues(self) -> List[Dict[str, Any]]:
        """Find basic code issues."""
        issues = []
        
        for node in ast.walk(self.tree):
            # Long functions
            if isinstance(node, ast.FunctionDef):
                length = (node.end_lineno - node.lineno) if hasattr(node, 'end_lineno') else 0
                if length > 50:
                    issues.append({
                        'type': 'long_function',
                        'line': node.lineno,
                        'name': node.name,
                        'severity': 'medium',
                        'description': f'Function {node.name} is {length} lines (>50)'
                    })
            
            # Dangerous imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in ['eval', 'exec', 'pickle']:
                        issues.append({
                            'type': 'dangerous_import',
                            'line': node.lineno,
                            'name': alias.name,
                            'severity': 'high',
                            'description': f'Dangerous import: {alias.name}'
                        })
            
            # Missing docstrings
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                if not ast.get_docstring(node):
                    issues.append({
                        'type': 'missing_docstring',
                        'line': node.lineno,
                        'name': node.name,
                        'severity': 'low',
                        'description': f'{node.__class__.__name__} {node.name} has no docstring'
                    })
        
        return issues


# =============================================================================
# PART 2: Runtime Inspector (from inspector.py)
# =============================================================================

class TimeoutException(Exception):
    """Custom exception for timeouts."""
    pass


class RuntimeInspector(bdb.Bdb):
    """Run script until specific line and capture variable state."""
    
    def __init__(self, target_file: str, target_line: int, var_names: Optional[Set[str]]):
        super().__init__()
        self.target_file = os.path.normcase(os.path.abspath(target_file))
        self.target_line = target_line
        self.var_names = var_names
        self.snapshot: Optional[Dict[str, Any]] = None
        self.hit = False
    
    def user_line(self, frame):
        """Called by bdb when a new line is about to be executed."""
        filename = os.path.normcase(os.path.abspath(frame.f_code.co_filename))
        lineno = frame.f_lineno
        
        if filename == self.target_file and lineno == self.target_line:
            self.hit = True
            self._capture_snapshot(frame)
            self.quitting = True
            sys.settrace(None)
        
        return self.dispatch_line
    
    def _capture_snapshot(self, frame):
        """Capture variable state from current frame."""
        locals_ = frame.f_locals
        globals_ = frame.f_globals
        vars_found: Dict[str, Any] = {}
        
        if self.var_names is None:  # All variables
            vars_found = locals_.copy()
        else:
            for name in self.var_names:
                if name in locals_:
                    vars_found[name] = locals_[name]
                elif name in globals_:
                    vars_found[name] = globals_[name]
        
        serialized = {}
        for name, value in vars_found.items():
            serialized[name] = {
                'type': type(value).__name__,
                'repr': repr(value),
            }
        
        if self.var_names is not None:
            for name in self.var_names - set(vars_found.keys()):
                serialized[name] = {'error': 'not_in_scope'}
        
        self.snapshot = {
            'file': self.target_file,
            'line': self.target_line,
            'timestamp': datetime.now().isoformat(),
            'variables': serialized
        }
    
    def run(self, script_args: List[str] = None):
        """Run the target script with timeout."""
        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutException(f"Script execution timed out")
        
        # Set timeout (10 seconds)
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(10)
        
        try:
            self.runpy(script_args or [])
        except TimeoutException as e:
            self.snapshot = {'error': str(e)}
        finally:
            signal.alarm(0)
    
    def runpy(self, script_args: List[str] = None):
        """Run script using runpy."""
        if script_args:
            sys.argv = [self.target_file] + script_args
        
        self.run_script(self.target_file)


# =============================================================================
# PART 3: Unified CLI
# =============================================================================

class FastInspectorCLI:
    """Unified command-line interface for fast code inspection."""
    
    def __init__(self):
        self.parser = self._create_parser()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """Create argument parser."""
        parser = argparse.ArgumentParser(
            description='Fast Inspector - Unified Variable Inspection Tool',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Static analysis (find issues)
  python3 fast_inspector.py script.py
  
  # Runtime inspection (variables at line)
  python3 fast_inspector.py script.py --line 45 --vars x,y,z
  
  # All variables at line
  python3 fast_inspector.py script.py --line 100 --all
  
  # With timeout
  python3 fast_inspector.py script.py --line 50 --all --timeout 30
            """
        )
        
        # Positional
        parser.add_argument('file', type=self._validate_file,
                          help='Python file to inspect')
        
        # Optional
        parser.add_argument('--line', type=int,
                          help='Line number to inspect (runtime mode)')
        parser.add_argument('--vars', type=str,
                          help='Comma-separated variables (e.g., "x,y,z")')
        parser.add_argument('--all', action='store_true',
                          help='Inspect all variables at line')
        parser.add_argument('--timeout', type=int, default=10,
                          help='Timeout in seconds (default: 10)')
        parser.add_argument('--output', choices=['json', 'text'], default='json',
                          help='Output format')
        parser.add_argument('--scan', action='store_true',
                          help='Static analysis mode (find issues)')
        
        return parser
    
    def _validate_file(self, path: str) -> Path:
        """Validate file path."""
        p = Path(path)
        if not p.exists():
            raise argparse.ArgumentTypeError(f'File not found: {path}')
        if not p.suffix == '.py':
            raise argparse.ArgumentTypeError(f'Not a Python file: {path}')
        return p
    
    def run_static_analysis(self, file_path: Path) -> Dict[str, Any]:
        """Run static analysis."""
        inspector = StaticInspector(str(file_path))
        
        issues = inspector.find_issues()
        variables = inspector.get_variables_at_line(1)  # All variables
        
        return {
            'mode': 'static',
            'file': str(file_path),
            'lines': len(inspector.lines),
            'issues': issues,
            'issue_count': len(issues),
            'variables': list(variables.keys()),
            'variable_count': len(variables)
        }
    
    def run_runtime_inspection(self, file_path: Path, line: int, 
                               var_names: Optional[Set[str]], timeout: int) -> Dict[str, Any]:
        """Run runtime inspection."""
        inspector = RuntimeInspector(str(file_path), line, var_names)
        inspector.run([])
        
        return {
            'mode': 'runtime',
            'file': str(file_path),
            'line': line,
            'timeout': timeout,
            'snapshot': inspector.snapshot
        }
    
    def main(self, args: List[str] = None):
        """Main entry point."""
        parsed = self.parser.parse_args(args)
        
        if parsed.scan or (not parsed.line and not parsed.all):
            # Static analysis mode
            result = self.run_static_analysis(parsed.file)
        else:
            # Runtime inspection mode
            var_names = set(parsed.vars.split(',')) if parsed.vars else None
            if parsed.all:
                var_names = None  # All variables
            
            result = self.run_runtime_inspection(
                parsed.file, parsed.line, var_names, parsed.timeout
            )
        
        # Output
        if parsed.output == 'json':
            print(json.dumps(result, indent=2, default=str))
        else:
            self._print_text(result)
        
        return result
    
    def _print_text(self, result: Dict[str, Any]):
        """Print text output."""
        print(f"File: {result['file']}")
        
        if result['mode'] == 'static':
            print(f"Lines: {result['lines']}")
            print(f"Issues found: {result['issue_count']}")
            for issue in result['issues'][:10]:
                print(f"  Line {issue['line']}: [{issue['severity']}] {issue['description']}")
        else:
            print(f"Line: {result['line']}")
            if 'snapshot' in result and result['snapshot']:
                if 'variables' in result['snapshot']:
                    print("Variables:")
                    for name, info in result['snapshot']['variables'].items():
                        print(f"  {name}: {info.get('type', 'unknown')} = {info.get('repr', 'N/A')}")


def main():
    """Main function."""
    cli = FastInspectorCLI()
    cli.main()


if __name__ == '__main__':
    main()
