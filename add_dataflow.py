#!/usr/bin/env python3
"""
add_dataflow.py - Add dataflow/dependency analysis to patterns.json

Usage:
    python add_dataflow.py patterns.json
    python add_dataflow.py patterns.json --output patterns_with_dataflow.json
"""

import json
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Set


class DataflowAnalyzer:
    """Add dataflow and dependency analysis to patterns.json."""
    
    def __init__(self, data: Dict):
        self.data = data
        self.units = data.get('units', [])
        
        # Build name-to-unit map
        self.name_to_unit = {}
        for unit in self.units:
            self.name_to_unit[unit['name']] = unit
        
        # Track data flows
        self.data_flows = []
        self.call_graph = {}
    
    def analyze_dependencies(self):
        """Analyze inter-unit dependencies."""
        print("🔍 Analyzing dependencies...")
        
        for unit in self.units:
            calls = unit.get('calls', [])
            deps = []
            
            # Find calls that match other units
            for call in calls:
                if call in self.name_to_unit:
                    deps.append({
                        'target': call,
                        'type': 'call',
                        'source': unit['name']
                    })
                    self.data_flows.append({
                        'from': unit['name'],
                        'to': call,
                        'type': 'call'
                    })
            
            # Add depends_on field
            unit['depends_on'] = [d['target'] for d in deps]
            unit['dependency_count'] = len(deps)
            
            # Build call graph
            self.call_graph[unit['name']] = [d['target'] for d in deps]
        
        # Find callers (reverse dependencies)
        for unit in self.units:
            callers = []
            for other_unit in self.units:
                if unit['name'] in other_unit.get('depends_on', []):
                    callers.append(other_unit['name'])
            
            unit['called_by'] = callers
            unit['caller_count'] = len(callers)
    
    def detect_taint_sources(self):
        """Detect potential taint sources (user input, file I/O, network)."""
        print("🔍 Detecting taint sources...")
        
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
            
            # Check for file input
            if calls & set(taint_patterns['file_input']):
                taint_sources.append('file_input')
            
            # Check for network input
            if calls & set(taint_patterns['network_input']):
                taint_sources.append('network_input')
            
            # Check for user input
            if calls & set(taint_patterns['user_input']):
                taint_sources.append('user_input')
            
            # Check for database operations
            if 'database' in patterns or calls & set(taint_patterns['database']):
                taint_sources.append('database')
            
            unit['taint_sources'] = taint_sources
            unit['has_taint'] = len(taint_sources) > 0
            
            # Add security risk if taint without sanitization
            if taint_sources and 'error-handling' not in patterns:
                if 'security_risks' not in unit:
                    unit['security_risks'] = []
                
                # Check if not already added
                existing_risks = [r.get('risk', '') for r in unit.get('security_risks', [])]
                if 'Unsanitized Input' not in existing_risks:
                    unit['security_risks'].append({
                        'risk': 'Unsanitized Input',
                        'severity': 'Medium',
                        'location': 'Input handling',
                        'evidence': f"Has {', '.join(taint_sources)} but may lack validation"
                    })
    
    def detect_sink_nodes(self):
        """Detect potential sink nodes (where tainted data could cause harm)."""
        print("🔍 Detecting sink nodes...")
        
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
                if calls & set(sink_calls):
                    sinks.append({
                        'type': sink_type,
                        'calls': list(calls & set(sink_calls))
                    })
            
            unit['sink_nodes'] = sinks
            unit['has_sinks'] = len(sinks) > 0
            
            # Check for taint flow risk (source → sink without sanitization)
            if unit.get('has_taint') and unit.get('has_sinks'):
                if 'security_risks' not in unit:
                    unit['security_risks'] = []
                
                existing_risks = [r.get('risk', '') for r in unit.get('security_risks', [])]
                if 'Potential Injection' not in existing_risks:
                    unit['security_risks'].append({
                        'risk': 'Potential Injection',
                        'severity': 'High',
                        'location': 'Source to sink flow',
                        'evidence': f"Has both taint sources ({unit.get('taint_sources', [])}) and sinks ({[s['type'] for s in sinks]})"
                    })
    
    def analyze(self):
        """Run all dataflow analyses."""
        self.analyze_dependencies()
        self.detect_taint_sources()
        self.detect_sink_nodes()
        
        # Add summary
        self.data['dataflow_summary'] = {
            'total_data_flows': len(self.data_flows),
            'units_with_taint': sum(1 for u in self.units if u.get('has_taint')),
            'units_with_sinks': sum(1 for u in self.units if u.get('has_sinks')),
            'high_risk_flows': sum(1 for u in self.units if u.get('has_taint') and u.get('has_sinks'))
        }
        
        return self.data


def main():
    parser = argparse.ArgumentParser(
        description='Add dataflow analysis to patterns.json',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python add_dataflow.py patterns.json
  python add_dataflow.py patterns.json --output patterns_with_dataflow.json

Workflow:
  1. python generate_patterns.py code.py → patterns.json
  2. python add_dataflow.py patterns.json → adds depends_on, taint, sinks
  3. python ai_enhancer.py patterns.json --merge → enhanced with dataflow
        """
    )
    
    parser.add_argument('input_file', type=str, help='Input patterns.json file')
    parser.add_argument('-o', '--output', type=str, default=None,
                        help='Output file (default: modifies input)')
    
    args = parser.parse_args()
    
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"❌ File not found: {input_path}")
        sys.exit(1)
    
    print(f"📄 Loading: {input_path}")
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Analyze
    analyzer = DataflowAnalyzer(data)
    enhanced_data = analyzer.analyze()
    
    # Save
    output_path = Path(args.output) if args.output else input_path
    print(f"💾 Saving: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(enhanced_data, f, indent=2)
    
    # Print summary
    summary = enhanced_data.get('dataflow_summary', {})
    print()
    print("=" * 60)
    print("📊 Dataflow Analysis Summary")
    print("=" * 60)
    print(f"  Total data flows: {summary.get('total_data_flows', 0)}")
    print(f"  Units with taint sources: {summary.get('units_with_taint', 0)}")
    print(f"  Units with sink nodes: {summary.get('units_with_sinks', 0)}")
    print(f"  High-risk flows (source→sink): {summary.get('high_risk_flows', 0)}")
    print("=" * 60)
    print()
    print(f"✅ Dataflow analysis complete: {output_path}")


if __name__ == '__main__':
    main()
