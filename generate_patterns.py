#!/usr/bin/env python3
"""
generate_patterns.py - Extract code patterns as JSON shorthand

Usage:
    python generate_patterns.py path/to/code.py
    python generate_patterns.py path/to/code.py output.json

Output:
    patterns.json - Structured shorthand with patterns, risks, and calls
"""

import ast
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional


class PatternExtractor(ast.NodeVisitor):
    """Extract patterns from Python code using AST parsing."""
    
    def __init__(self, source_code: str, file_path: str = ''):
        self.source_code = source_code
        self.file_path = file_path
        self.lines = source_code.splitlines()
        self.result: Dict[str, Any] = {
            'metadata': {},
            'architecture': {},
            'units': []
        }
        self._parent_map: Dict[ast.AST, ast.AST] = {}
        self._import_map: Dict[str, str] = {}  # alias -> module
    
    def visit(self, node: ast.AST) -> Any:
        """Track parent nodes for context."""
        for child in ast.iter_child_nodes(node):
            self._parent_map[child] = node
        return super().visit(node)
    
    def visit_Module(self, node: ast.Module):
        """Extract module metadata and architecture."""
        imports, from_imports = self._extract_imports(node)
        
        self.result['metadata'] = {
            'file': self.file_path,
            'loc': len(self.lines),
            'imports': imports,
            'from_imports': from_imports,
            'has_main': any(
                isinstance(n, ast.FunctionDef) and n.name == '__main__'
                for n in node.body
            ),
            'total_classes': sum(1 for n in node.body if isinstance(n, ast.ClassDef)),
            'total_functions': sum(
                1 for n in node.body 
                if isinstance(n, ast.FunctionDef) and not self._is_method(n)
            )
        }
        
        self.result['architecture'] = {
            'layers': self._detect_layers(node),
            'entry_points': self._find_entry_points(node),
            'dependencies': imports + from_imports
        }
        
        self.generic_visit(node)
    
    def visit_ClassDef(self, node: ast.ClassDef):
        """Extract class as a unit."""
        methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
        base_classes = [
            self._get_base_name(base) for base in node.bases
        ]
        
        unit = {
            'type': 'class',
            'name': node.name,
            'line': node.lineno,
            'end_line': getattr(node, 'end_lineno', 0),
            'size': len(methods),
            'loc': (getattr(node, 'end_lineno', 0) - node.lineno) if hasattr(node, 'end_lineno') else 0,
            'doc': ast.get_docstring(node),
            'bases': base_classes,
            'methods': methods,
            'method_count': len(methods),
            'patterns': self._get_patterns(node),
            'calls': self._get_calls(node),
            'risks': self._get_risks(node),
            'attributes': self._get_attributes(node)
        }
        self.result['units'].append(unit)
        self.generic_visit(node)
    
    def visit_FunctionDef(self, node: ast.FunctionDef):
        """Extract top-level function (not methods)."""
        parent = self._parent_map.get(node)
        if not isinstance(parent, ast.ClassDef):
            unit = {
                'type': 'function',
                'name': node.name,
                'line': node.lineno,
                'end_line': getattr(node, 'end_lineno', 0),
                'size': (node.end_lineno - node.lineno) if hasattr(node, 'end_lineno') else 0,
                'doc': ast.get_docstring(node),
                'args': self._get_args(node),
                'patterns': self._get_patterns(node),
                'calls': self._get_calls(node),
                'risks': self._get_risks(node),
                'decorators': [self._get_decorator_name(d) for d in node.decorator_list]
            }
            self.result['units'].append(unit)
        self.generic_visit(node)
    
    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        """Extract async functions."""
        parent = self._parent_map.get(node)
        if not isinstance(parent, ast.ClassDef):
            unit = {
                'type': 'async_function',
                'name': node.name,
                'line': node.lineno,
                'end_line': getattr(node, 'end_lineno', 0),
                'size': (node.end_lineno - node.lineno) if hasattr(node, 'end_lineno') else 0,
                'doc': ast.get_docstring(node),
                'args': self._get_args(node),
                'patterns': self._get_patterns(node),
                'calls': self._get_calls(node),
                'risks': self._get_risks(node),
                'decorators': [self._get_decorator_name(d) for d in node.decorator_list]
            }
            self.result['units'].append(unit)
        self.generic_visit(node)
    
    # Helper methods
    
    def _is_method(self, node: ast.FunctionDef) -> bool:
        """Check if function is a method (has self param)."""
        return bool(node.args.args and node.args.args[0].arg in ['self', 'cls'])
    
    def _extract_imports(self, node: ast.Module) -> tuple:
        """Extract all imports."""
        imports = []
        from_imports = []
        
        for n in node.body:
            if isinstance(n, ast.Import):
                for alias in n.names:
                    name = alias.asname if alias.asname else alias.name
                    imports.append(name)
                    self._import_map[name] = alias.name
            elif isinstance(n, ast.ImportFrom):
                module = n.module or ''
                names = [a.asname if a.asname else a.name for a in n.names]
                from_imports.append(f"{module}::{names}")
                for alias in n.names:
                    name = alias.asname if alias.asname else alias.name
                    self._import_map[name] = f"{module}.{alias.name}"
        
        return imports, from_imports
    
    def _get_base_name(self, node: ast.AST) -> str:
        """Get base class name."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_base_name(node.value)}.{node.attr}"
        return str(node)
    
    def _get_decorator_name(self, node: ast.AST) -> str:
        """Get decorator name."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        elif isinstance(node, ast.Call):
            return self._get_decorator_name(node.func)
        return str(node)
    
    def _get_args(self, node: ast.FunctionDef) -> List[str]:
        """Extract function arguments."""
        args = []
        for arg in node.args.args:
            arg_str = arg.arg
            if arg.annotation:
                arg_str += f": {ast.unparse(arg.annotation) if hasattr(ast, 'unparse') else '?'}"
            args.append(arg_str)
        if node.args.vararg:
            args.append(f"*{node.args.vararg.arg}")
        if node.args.kwarg:
            args.append(f"**{node.args.kwarg.arg}")
        return args
    
    def _get_attributes(self, node: ast.ClassDef) -> List[str]:
        """Extract class attributes from __init__."""
        attrs = []
        for n in node.body:
            if isinstance(n, ast.FunctionDef) and n.name == '__init__':
                for stmt in ast.walk(n):
                    if isinstance(stmt, ast.Assign):
                        for target in stmt.targets:
                            if isinstance(target, ast.Attribute) and \
                               isinstance(target.value, ast.Name) and \
                               target.value.id == 'self':
                                attrs.append(target.attr)
        return attrs
    
    def _get_patterns(self, node: ast.AST) -> List[str]:
        """Detect behavioral patterns."""
        patterns = set()
        
        for child in ast.walk(node):
            # Control flow
            if isinstance(child, (ast.For, ast.While)):
                patterns.add('loop')
                if isinstance(child, ast.For) and getattr(child, 'orelse', None):
                    patterns.add('loop-else')
            if isinstance(child, ast.If):
                patterns.add('conditional')
            if isinstance(child, ast.Try):
                patterns.add('error-handling')
            if isinstance(child, ast.With):
                patterns.add('context-manager')
            if isinstance(child, ast.Match):  # Python 3.10+
                patterns.add('pattern-matching')
            
            # Function calls
            if isinstance(child, ast.Call):
                func = child.func
                
                # IO operations
                if hasattr(func, 'id') and func.id in ['open', 'read', 'write', 'connect']:
                    patterns.add('IO')
                
                # Database operations
                if hasattr(func, 'attr') and func.attr in ['execute', 'commit', 'rollback', 'cursor']:
                    patterns.add('database')
                
                # Network operations
                if hasattr(func, 'id') and func.id in ['request', 'get', 'post', 'send']:
                    patterns.add('network')
                
                # File operations
                if hasattr(func, 'attr') and func.attr in ['read', 'write', 'open', 'close']:
                    patterns.add('file-ops')
                
                # Hashing/crypto
                if hasattr(func, 'attr') and func.attr in ['sha256', 'md5', 'hash', 'encrypt']:
                    patterns.add('crypto')
                
                # Logging
                if hasattr(func, 'id') and func.id in ['log', 'info', 'debug', 'warning', 'error']:
                    patterns.add('logging')
            
            # Comprehensions
            if isinstance(child, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
                patterns.add('comprehension')
            
            # Lambda
            if isinstance(child, ast.Lambda):
                patterns.add('lambda')
            
            # Yield
            if isinstance(child, (ast.Yield, ast.YieldFrom)):
                patterns.add('generator')
            
            # Async
            if isinstance(child, ast.Await):
                patterns.add('async-await')
        
        return sorted(list(patterns))
    
    def _get_calls(self, node: ast.AST) -> List[str]:
        """Extract external function/method calls."""
        calls = set()
        
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                func = child.func
                
                if isinstance(func, ast.Name):
                    calls.add(func.id)
                elif isinstance(func, ast.Attribute):
                    calls.add(func.attr)
        
        return sorted(list(calls))
    
    def _get_dependencies(self, node: ast.AST, all_names: Dict[str, str]) -> List[str]:
        """Extract dependencies on other units (classes/functions)."""
        deps = set()
        
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                func = child.func
                name = None
                
                if isinstance(func, ast.Name):
                    name = func.id
                elif isinstance(func, ast.Attribute):
                    name = func.attr
                
                if name and name in all_names:
                    deps.add(name)
        
        return sorted(list(deps))
    
    def _get_risks(self, node: ast.AST) -> List[str]:
        """Detect potential risks and anti-patterns."""
        risks = []
        
        if isinstance(node, ast.ClassDef):
            methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
            if len(methods) > 20:
                risks.append('potential_god_class')
            if len(methods) > 30:
                risks.append('god_class')
            
            # Check for mixed responsibilities
            has_db = False
            has_io = False
            has_logic = False
            for method in methods:
                patterns = self._get_patterns(method)
                if 'database' in patterns:
                    has_db = True
                if 'IO' in patterns:
                    has_io = True
                if 'loop' in patterns or 'conditional' in patterns:
                    has_logic = True
            
            if sum([has_db, has_io, has_logic]) >= 3:
                risks.append('mixed_responsibilities')
        
        if isinstance(node, ast.FunctionDef):
            size = (node.end_lineno - node.lineno) if hasattr(node, 'end_lineno') else 0
            if size > 50:
                risks.append('long_method')
            if size > 100:
                risks.append('very_long_method')
            
            # Check cyclomatic complexity (rough estimate)
            complexity = 1
            for child in ast.walk(node):
                if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler)):
                    complexity += 1
            if complexity > 10:
                risks.append('high_complexity')
            if complexity > 20:
                risks.append('very_high_complexity')
            
            # Check for too many parameters
            if len(node.args.args) > 5:
                risks.append('too_many_parameters')
            
            # Check for missing docstring
            if not ast.get_docstring(node):
                risks.append('missing_docstring')
        
        # Check for dangerous patterns
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                func = child.func
                
                # Eval/exec usage
                if isinstance(func, ast.Name) and func.id in ['eval', 'exec', 'compile']:
                    risks.append('dangerous_eval')
                
                # Shell injection risk
                if isinstance(func, ast.Attribute) and func.attr == 'system':
                    risks.append('shell_injection_risk')
                
                # Pickle security
                if isinstance(func, ast.Name) and func.id == 'pickle':
                    risks.append('pickle_security_risk')
        
        return sorted(list(set(risks)))
    
    def _detect_layers(self, node: ast.Module) -> List[str]:
        """Detect architectural layers based on class/function names."""
        layers = []
        
        for n in node.body:
            if isinstance(n, ast.ClassDef):
                name_lower = n.name.lower()
                if 'model' in name_lower or 'entity' in name_lower:
                    layers.append('model')
                elif 'service' in name_lower or 'manager' in name_lower:
                    layers.append('service')
                elif 'controller' in name_lower or 'handler' in name_lower or 'view' in name_lower:
                    layers.append('controller')
                elif 'repository' in name_lower or 'dao' in name_lower:
                    layers.append('repository')
                elif 'database' in name_lower or 'db' in name_lower:
                    layers.append('database')
        
        return sorted(list(set(layers)))
    
    def _find_entry_points(self, node: ast.Module) -> List[str]:
        """Find potential entry points."""
        entry_points = []
        
        for n in node.body:
            if isinstance(n, ast.FunctionDef) and n.name in ['main', 'run', 'start', 'init']:
                entry_points.append(n.name)
            elif isinstance(n, ast.ClassDef) and n.name in ['App', 'Application', 'Server']:
                entry_points.append(n.name)
        
        return entry_points
    
    def extract(self) -> Dict[str, Any]:
        """Run extraction and return result."""
        tree = ast.parse(self.source_code)
        self.visit(tree)
        
        # Add summary
        self.result['summary'] = {
            'total_units': len(self.result['units']),
            'classes': sum(1 for u in self.result['units'] if u['type'] == 'class'),
            'functions': sum(1 for u in self.result['units'] if u['type'] in ['function', 'async_function']),
            'high_risk_units': sum(
                1 for u in self.result['units'] 
                if any(r in u.get('risks', []) for r in ['god_class', 'very_long_method', 'dangerous_eval'])
            ),
            'compression_ratio': f"{len(self.source_code) / len(json.dumps(self.result, indent=2)):.1f}x"
        }
        
        return self.result


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python generate_patterns.py <file.py> [output.json]")
        print()
        print("Arguments:")
        print("  file.py      - Python file to analyze")
        print("  output.json  - Output file (default: patterns.json)")
        print()
        print("Example:")
        print("  python generate_patterns.py mycode.py")
        print("  python generate_patterns.py mycode.py output.json")
        sys.exit(1)
    
    input_file = Path(sys.argv[1])
    output_file = Path(sys.argv[2]) if len(sys.argv) > 2 else input_file.parent / 'patterns.json'
    
    if not input_file.exists():
        print(f"❌ File not found: {input_file}")
        sys.exit(1)
    
    print(f"📄 Reading: {input_file}")
    with open(input_file, 'r', encoding='utf-8') as f:
        code = f.read()
    
    print(f"🔍 Extracting patterns...")
    extractor = PatternExtractor(code, str(input_file))
    result = extractor.extract()
    
    print(f"💾 Writing: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    
    print()
    print(f"✅ Done!")
    print(f"   LOC: {result['metadata']['loc']}")
    print(f"   Total units: {result['summary']['total_units']}")
    print(f"   Classes: {result['summary']['classes']}")
    print(f"   Functions: {result['summary']['functions']}")
    print(f"   High-risk units: {result['summary']['high_risk_units']}")
    print(f"   Compression: {result['summary']['compression_ratio']}")
    print()
    print(f"Next step: Use patterns.json with your AI tool for analysis")


if __name__ == '__main__':
    main()
