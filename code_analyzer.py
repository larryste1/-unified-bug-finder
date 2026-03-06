#!/usr/bin/env python3
"""
Code Analyzer - AI-Powered Codebase Intelligence Platform

Combines pattern extraction, dataflow analysis, and AI enhancement
into a single unified tool.

Usage:
    python3 code_analyzer.py path/to/code.py                    # Basic analysis
    python3 code_analyzer.py path/to/code.py --dataflow         # + Dataflow
    python3 code_analyzer.py path/to/code.py --ai-enhance       # + AI prompt
    python3 code_analyzer.py path/to/code.py --ai-enhance --response ai.json  # + Merge
"""

import ast
import json
import sys
import argparse
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple

try:
    import requests
except ImportError:
    requests = None


# =============================================================================
# PART 1: Pattern Extraction (from generate_patterns.py)
# =============================================================================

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
        self._all_names: Dict[str, str] = {}
    
    def visit(self, node: ast.AST) -> Any:
        for child in ast.iter_child_nodes(node):
            self._parent_map[child] = node
        return super().visit(node)
    
    def visit_Module(self, node: ast.Module):
        """Extract module metadata and architecture."""
        imports, from_imports = self._extract_imports(node)
        
        # Build map of all defined names
        self._all_names = {}
        for n in node.body:
            if isinstance(n, ast.ClassDef):
                self._all_names[n.name] = 'class'
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._all_names[n.name] = 'function'
        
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
        base_classes = [self._get_base_name(base) for base in node.bases]
        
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
        """Extract top-level function."""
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
        return bool(node.args.args and node.args.args[0].arg in ['self', 'cls'])
    
    def _extract_imports(self, node: ast.Module) -> tuple:
        imports = []
        from_imports = []
        
        for n in node.body:
            if isinstance(n, ast.Import):
                for alias in n.names:
                    name = alias.asname if alias.asname else alias.name
                    imports.append(name)
            elif isinstance(n, ast.ImportFrom):
                module = n.module or ''
                names = [a.asname if a.asname else a.name for a in n.names]
                from_imports.append(f"{module}::{names}")
        
        return imports, from_imports
    
    def _get_base_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_base_name(node.value)}.{node.attr}"
        return str(node)
    
    def _get_decorator_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        elif isinstance(node, ast.Call):
            return self._get_decorator_name(node.func)
        return str(node)
    
    def _get_args(self, node: ast.FunctionDef) -> List[str]:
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
            if isinstance(child, (ast.For, ast.While)):
                patterns.add('loop')
            if isinstance(child, ast.If):
                patterns.add('conditional')
            if isinstance(child, ast.Try):
                patterns.add('error-handling')
            if isinstance(child, ast.With):
                patterns.add('context-manager')
            if isinstance(child, ast.Match):
                patterns.add('pattern-matching')
            
            if isinstance(child, ast.Call):
                func = child.func
                if hasattr(func, 'id') and func.id in ['open', 'read', 'write', 'connect']:
                    patterns.add('IO')
                if hasattr(func, 'attr') and func.attr in ['execute', 'commit', 'rollback', 'cursor']:
                    patterns.add('database')
                if hasattr(func, 'id') and func.id in ['request', 'get', 'post', 'send']:
                    patterns.add('network')
                if hasattr(func, 'attr') and func.attr in ['read', 'write', 'open', 'close']:
                    patterns.add('file-ops')
                if hasattr(func, 'attr') and func.attr in ['sha256', 'md5', 'hash', 'encrypt']:
                    patterns.add('crypto')
                if hasattr(func, 'id') and func.id in ['log', 'info', 'debug', 'warning', 'error']:
                    patterns.add('logging')
            
            if isinstance(child, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
                patterns.add('comprehension')
            if isinstance(child, ast.Lambda):
                patterns.add('lambda')
            if isinstance(child, (ast.Yield, ast.YieldFrom)):
                patterns.add('generator')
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
    
    def _get_risks(self, node: ast.AST) -> List[str]:
        """Detect potential risks and anti-patterns."""
        risks = []
        
        if isinstance(node, ast.ClassDef):
            methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
            if len(methods) > 20:
                risks.append('potential_god_class')
            if len(methods) > 30:
                risks.append('god_class')
            
            has_db = has_io = has_logic = False
            for method in methods:
                patterns = self._get_patterns(method)
                if 'database' in patterns: has_db = True
                if 'IO' in patterns: has_io = True
                if 'loop' in patterns or 'conditional' in patterns: has_logic = True
            
            if sum([has_db, has_io, has_logic]) >= 3:
                risks.append('mixed_responsibilities')
        
        if isinstance(node, ast.FunctionDef):
            size = (node.end_lineno - node.lineno) if hasattr(node, 'end_lineno') else 0
            if size > 50:
                risks.append('long_method')
            if size > 100:
                risks.append('very_long_method')
            
            complexity = 1
            for child in ast.walk(node):
                if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler)):
                    complexity += 1
            if complexity > 10:
                risks.append('high_complexity')
            if complexity > 20:
                risks.append('very_high_complexity')
            
            if len(node.args.args) > 5:
                risks.append('too_many_parameters')
            
            if not ast.get_docstring(node):
                risks.append('missing_docstring')
        
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                func = child.func
                if isinstance(func, ast.Name) and func.id in ['eval', 'exec', 'compile']:
                    risks.append('dangerous_eval')
                if isinstance(func, ast.Attribute) and func.attr == 'system':
                    risks.append('shell_injection_risk')
                if isinstance(func, ast.Name) and func.id == 'pickle':
                    risks.append('pickle_security_risk')
        
        return sorted(list(set(risks)))
    
    def _detect_layers(self, node: ast.Module) -> List[str]:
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


# =============================================================================
# PART 2: Dataflow Analysis (from add_dataflow.py)
# =============================================================================

class DataflowAnalyzer:
    """Add dataflow and dependency analysis to patterns."""
    
    def __init__(self, data: Dict):
        self.data = data
        self.units = data.get('units', [])
        self.name_to_unit = {u['name']: u for u in self.units}
        self.data_flows = []
        self.call_graph = {}
    
    def analyze_dependencies(self):
        """Analyze inter-unit dependencies."""
        for unit in self.units:
            calls = unit.get('calls', [])
            deps = []
            
            for call in calls:
                if call in self.name_to_unit:
                    deps.append({'target': call, 'type': 'call', 'source': unit['name']})
                    self.data_flows.append({'from': unit['name'], 'to': call, 'type': 'call'})
            
            unit['depends_on'] = [d['target'] for d in deps]
            unit['dependency_count'] = len(deps)
            self.call_graph[unit['name']] = [d['target'] for d in deps]
        
        for unit in self.units:
            callers = [u['name'] for u in self.units if unit['name'] in u.get('depends_on', [])]
            unit['called_by'] = callers
            unit['caller_count'] = len(callers)
    
    def detect_taint_sources(self):
        """Detect potential taint sources."""
        taint_patterns = {
            'file_input': ['open', 'read', 'readlines', 'load', 'loads'],
            'network_input': ['request', 'get', 'post', 'recv', 'fetch'],
            'user_input': ['input', 'argv', 'stdin'],
            'database': ['execute', 'query', 'cursor']
        }
        
        for unit in self.units:
            calls = set(unit.get('calls', []))
            patterns = set(unit.get('patterns', []))
            taint_sources = []
            
            for category, keywords in taint_patterns.items():
                if calls & set(keywords):
                    taint_sources.append(category)
            
            unit['taint_sources'] = taint_sources
            unit['has_taint'] = len(taint_sources) > 0
            
            if taint_sources and 'error-handling' not in patterns:
                if 'security_risks' not in unit:
                    unit['security_risks'] = []
                existing = [r.get('risk', '') for r in unit.get('security_risks', [])]
                if 'Unsanitized Input' not in existing:
                    unit['security_risks'].append({
                        'risk': 'Unsanitized Input',
                        'severity': 'Medium',
                        'location': 'Input handling',
                        'evidence': f"Has {', '.join(taint_sources)} but may lack validation"
                    })
    
    def detect_sink_nodes(self):
        """Detect potential sink nodes."""
        sink_patterns = {
            'code_execution': ['eval', 'exec', 'compile'],
            'shell_command': ['system', 'popen', 'subprocess', 'call'],
            'file_write': ['write', 'dump', 'save'],
            'sql_execution': ['execute', 'executemany']
        }
        
        for unit in self.units:
            calls = set(unit.get('calls', []))
            sinks = []
            
            for sink_type, sink_calls in sink_patterns.items():
                match = calls & set(sink_calls)
                if match:
                    sinks.append({'type': sink_type, 'calls': list(match)})
            
            unit['sink_nodes'] = sinks
            unit['has_sinks'] = len(sinks) > 0
            
            if unit.get('has_taint') and unit.get('has_sinks'):
                if 'security_risks' not in unit:
                    unit['security_risks'] = []
                existing = [r.get('risk', '') for r in unit.get('security_risks', [])]
                if 'Potential Injection' not in existing:
                    unit['security_risks'].append({
                        'risk': 'Potential Injection',
                        'severity': 'High',
                        'location': 'Source to sink flow',
                        'evidence': f"Has both taint sources and sinks"
                    })
    
    def analyze(self) -> Dict:
        """Run all dataflow analyses."""
        self.analyze_dependencies()
        self.detect_taint_sources()
        self.detect_sink_nodes()
        
        self.data['dataflow_summary'] = {
            'total_data_flows': len(self.data_flows),
            'units_with_taint': sum(1 for u in self.units if u.get('has_taint')),
            'units_with_sinks': sum(1 for u in self.units if u.get('has_sinks')),
            'high_risk_flows': sum(1 for u in self.units if u.get('has_taint') and u.get('has_sinks'))
        }
        
        return self.data


# =============================================================================
# PART 3: AI Enhancement (from ai_enhancer.py)
# =============================================================================

class AIEnhancer:
    """Generate AI enhancement prompt and merge responses."""
    
    def __init__(self, data: Dict, provider: str = 'generic'):
        self.data = data
        self.provider = provider
    
    def build_unit_summary(self, unit: Dict) -> str:
        """Build concise unit summary for prompt."""
        lines = [
            f"### {unit['type'].upper()}: {unit['name']}",
            f"**Location:** Line {unit.get('line', '?')}",
            f"**Size:** {unit.get('size', '?')} methods/lines, {unit.get('loc', '?')} LOC",
        ]
        
        if unit.get('doc'):
            lines.append(f"**Doc:** {unit['doc'][:100]}{'...' if len(unit['doc']) > 100 else ''}")
        
        if unit.get('methods'):
            lines.append(f"**Methods:** {', '.join(unit['methods'][:10])}{'...' if len(unit['methods']) > 10 else ''}")
        
        if unit.get('patterns'):
            lines.append(f"**Patterns:** {', '.join(unit['patterns'])}")
        
        if unit.get('calls'):
            lines.append(f"**Calls:** {', '.join(unit['calls'][:15])}{'...' if len(unit['calls']) > 15 else ''}")
        
        if unit.get('risks'):
            lines.append(f"**Detected Risks:** {', '.join(unit['risks'])}")
        
        if unit.get('depends_on'):
            lines.append(f"**Depends On:** {', '.join(unit['depends_on'][:10])}")
        
        if unit.get('taint_sources'):
            lines.append(f"**Taint Sources:** {', '.join(unit['taint_sources'])}")
        
        return '\n'.join(lines)
    
    def generate_prompt(self) -> str:
        """Generate complete enhancement prompt."""
        metadata = self.data.get('metadata', {})
        summary = self.data.get('summary', {})
        dataflow_summary = self.data.get('dataflow_summary', {})
        
        prompt = f"""# AI Enhancement Request for Pattern-Based Shorthand

**Source:** {metadata.get('file', 'Unknown')}
**Original LOC:** {metadata.get('loc', '?')}
**Units:** {summary.get('total_units', 0)} ({summary.get('classes', 0)} classes, {summary.get('functions', 0)} functions)
**High-Risk Units:** {summary.get('high_risk_units', 0)}
**Data Flows:** {dataflow_summary.get('total_data_flows', 0)}
**Taint Sources:** {dataflow_summary.get('units_with_taint', 0)}
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## 🎯 Your Task

Analyze each code unit below and provide structured insights:

### 1. Design Patterns
Identify design patterns (Visitor, Factory, Strategy, Observer, Singleton, Repository, etc.)

### 2. Anti-Patterns
Identify design problems (God Class, God Method, Tight Coupling, Feature Envy, etc.)

### 3. Security Risks
Identify vulnerabilities (SQL Injection, Path Traversal, Command Injection, Data Exposure, etc.)

### 4. Hardening Suggestions
Suggest improvements (input validation, error handling, parameterized queries, etc.)

### 5. Feature Ideas
Suggest enhancements (caching, async, monitoring, etc.)

---

## 📋 Code Units to Analyze

"""
        
        for i, unit in enumerate(self.data.get('units', []), 1):
            prompt += f"\n{'='*60}\n## Unit {i}/{len(self.data['units'])}\n\n"
            prompt += self.build_unit_summary(unit)
            prompt += f"\n\n---"
        
        prompt += """

## 📝 Output Format

For EACH unit, provide analysis in this exact JSON format:

```json
{
  "units": [
    {
      "name": "ClassName",
      "design_patterns": [
        {"name": "Visitor", "evidence": "ast.NodeVisitor subclass", "confidence": 0.95}
      ],
      "anti_patterns": [
        {"name": "God Class", "severity": "High", "evidence": "30 methods, mixed responsibilities"}
      ],
      "security_risks": [
        {"risk": "SQL Injection", "severity": "Medium", "location": "execute() calls", "evidence": "No parameterized queries"}
      ],
      "hardening": [
        {"suggestion": "Add try/except around DB ops", "priority": "P0", "effort": "Low"}
      ],
      "feature_ideas": [
        {"idea": "Add caching for repeated analysis", "effort": "Medium", "impact": "High"}
      ]
    }
  ]
}
```

## ✅ Guidelines

1. **Be specific** - Reference actual patterns, calls, and risks from the unit summary
2. **Evidence-based** - Don't hallucinate; use provided information only
3. **Prioritize ruthlessly** - P0 only for critical issues
4. **REQUIRED: Provide evidence** - Every non-empty field MUST have evidence from the unit summary
5. **If no insights found** - Return empty arrays BUT add "analysis_notes" explaining why
6. **Focus on high-risk units** - Units with `potential_god_class`, `long_method`, etc.

## 📊 Summary Statistics to Provide

At the end, provide:
- Total units analyzed: N
- Units with design patterns: N
- Units with anti-patterns: N
- Units with security risks: N
- Total hardening suggestions: N
- Total feature ideas: N

---

**Ready to analyze. Output JSON only (no markdown explanation).**
"""
        
        return prompt
    
    def validate_and_merge(self, ai_response: Dict) -> Tuple[int, List[str]]:
        """Validate AI response and merge into data."""
        validation_warnings = []
        ai_units = ai_response.get('units', [])
        merged_count = 0
        
        # Validate
        for ai_unit in ai_units:
            name = ai_unit.get('name', 'Unknown')
            fields = ['design_patterns', 'anti_patterns', 'security_risks', 'hardening', 'feature_ideas']
            filled = sum(1 for f in fields if ai_unit.get(f) and len(ai_unit[f]) > 0)
            
            if filled == 0 and not ai_unit.get('analysis_notes'):
                validation_warnings.append(f"  ⚠️  {name}: All fields empty, no analysis_notes")
            elif filled < 2:
                validation_warnings.append(f"  ⚠️  {name}: Only {filled}/5 fields filled")
        
        # Merge
        for unit in self.data.get('units', []):
            for ai_unit in ai_units:
                if unit['name'] == ai_unit['name']:
                    unit['design_patterns'] = ai_unit.get('design_patterns', [])
                    unit['anti_patterns'] = ai_unit.get('anti_patterns', [])
                    unit['security_risks'] = ai_unit.get('security_risks', [])
                    unit['hardening'] = ai_unit.get('hardening', [])
                    unit['feature_ideas'] = ai_unit.get('feature_ideas', [])
                    unit['ai_enhanced'] = True
                    unit['ai_merged_at'] = datetime.now().isoformat()
                    merged_count += 1
                    break
        
        return merged_count, validation_warnings


# =============================================================================
# PART 4: Main CLI (Unified Interface)
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Code Analyzer - AI-Powered Codebase Intelligence',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 code_analyzer.py path/to/code.py
  python3 code_analyzer.py path/to/code.py --dataflow
  python3 code_analyzer.py path/to/code.py --ai-enhance
  python3 code_analyzer.py path/to/code.py --ai-enhance --response ai_response.json
        """
    )
    
    parser.add_argument('input_file', type=str, help='Python file to analyze')
    parser.add_argument('-o', '--output', type=str, default=None, help='Output file prefix')
    parser.add_argument('--dataflow', action='store_true', help='Add dataflow analysis')
    parser.add_argument('--ai-enhance', action='store_true', dest='ai_enhance', help='Generate AI enhancement prompt')
    parser.add_argument('--response', type=str, default=None, help='AI response file (for merge)')
    parser.add_argument('--all', action='store_true', help='Run all analyses (patterns + dataflow + AI prompt)')
    
    args = parser.parse_args()
    
    # Validate input
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"❌ File not found: {input_path}")
        sys.exit(1)
    
    # Determine output prefix
    output_prefix = args.output or input_path.stem
    
    # Read source
    print(f"📄 Reading: {input_path}")
    with open(input_path, 'r', encoding='utf-8') as f:
        source_code = f.read()
    
    # Step 1: Extract patterns
    print(f"🔍 Extracting patterns...")
    extractor = PatternExtractor(source_code, str(input_path))
    data = extractor.extract()
    
    # Step 2: Add dataflow if requested
    if args.dataflow or args.all:
        print(f"🔍 Analyzing dataflow...")
        dataflow_analyzer = DataflowAnalyzer(data)
        data = dataflow_analyzer.analyze()
    
    # Save patterns.json
    patterns_file = f"{output_prefix}_patterns.json"
    print(f"💾 Saving: {patterns_file}")
    with open(patterns_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    
    # Step 3: Generate AI prompt if requested
    if args.ai_enhance or args.all:
        print(f"🤖 Generating AI enhancement prompt...")
        ai_enhancer = AIEnhancer(data)
        prompt = ai_enhancer.generate_prompt()
        
        prompt_file = f"{output_prefix}_enhancement_prompt.md"
        print(f"💾 Saving: {prompt_file}")
        with open(prompt_file, 'w', encoding='utf-8') as f:
            f.write(prompt)
        
        print()
        print("📋 Next Steps:")
        print("  1. Open the prompt file in your AI tool (Claude, Cursor, GPT, etc.)")
        print("  2. Get AI response (should be JSON)")
        print("  3. Save response as: ai_response.json")
        print("  4. Merge back: python3 code_analyzer.py code.py --ai-enhance --response ai_response.json")
    
    # Step 4: Merge AI response if provided
    if args.response:
        response_path = Path(args.response)
        if not response_path.exists():
            print(f"❌ Response file not found: {response_path}")
            sys.exit(1)
        
        print(f"\n🔀 Merging AI response: {response_path}")
        with open(response_path, 'r', encoding='utf-8') as f:
            ai_response = json.load(f)
        
        ai_enhancer = AIEnhancer(data)
        merged_count, warnings = ai_enhancer.validate_and_merge(ai_response)
        
        if warnings:
            print(f"\n⚠️  Validation Warnings ({len(warnings)} units):")
            for w in warnings[:10]:
                print(w)
            if len(warnings) > 10:
                print(f"  ... and {len(warnings) - 10} more")
        
        enhanced_file = f"{output_prefix}_patterns_enhanced.json"
        print(f"\n💾 Saving: {enhanced_file}")
        with open(enhanced_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        print(f"\n✅ Merged {merged_count}/{len(data['units'])} units with AI insights")
    
    # Print summary
    summary = data.get('summary', {})
    dataflow_summary = data.get('dataflow_summary', {})
    
    print()
    print("=" * 60)
    print("📊 Analysis Summary")
    print("=" * 60)
    print(f"  Total units: {summary.get('total_units', 0)}")
    print(f"  Classes: {summary.get('classes', 0)}")
    print(f"  Functions: {summary.get('functions', 0)}")
    print(f"  High-risk units: {summary.get('high_risk_units', 0)}")
    print(f"  Compression: {summary.get('compression_ratio', 'N/A')}")
    
    if dataflow_summary:
        print(f"\n  Data flows: {dataflow_summary.get('total_data_flows', 0)}")
        print(f"  Units with taint: {dataflow_summary.get('units_with_taint', 0)}")
        print(f"  Units with sinks: {dataflow_summary.get('units_with_sinks', 0)}")
        print(f"  High-risk flows: {dataflow_summary.get('high_risk_flows', 0)}")
    
    print("=" * 60)
    print()
    print(f"✅ Analysis complete!")


if __name__ == '__main__':
    main()
