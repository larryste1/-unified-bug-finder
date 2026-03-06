#!/usr/bin/env python3
"""
ai_enhancer.py - Generate AI enhancement prompt for pattern-based shorthand

Usage:
    python ai_enhancer.py patterns.json
    python ai_enhancer.py patterns.json --output enhancement_prompt.md
    python ai_enhancer.py patterns.json --provider claude  # Optimize for specific AI

Output:
    enhancement_prompt.md - Ready-to-use prompt with all units
    patterns_enhanced.json - After you paste AI response back
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


class PromptGenerator:
    """Generate AI enhancement prompt from patterns.json."""
    
    def __init__(self, data: Dict, provider: str = 'generic'):
        self.data = data
        self.provider = provider
        self.units = data.get('units', [])
    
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
        
        if unit.get('attributes'):
            lines.append(f"**Attributes:** {', '.join(unit['attributes'][:10])}{'...' if len(unit['attributes']) > 10 else ''}")
        
        return '\n'.join(lines)
    
    def generate_prompt(self) -> str:
        """Generate complete enhancement prompt."""
        
        metadata = self.data.get('metadata', {})
        summary = self.data.get('summary', {})
        
        prompt = f"""# AI Enhancement Request for Pattern-Based Shorthand

**Source:** {metadata.get('file', 'Unknown')}  
**Original LOC:** {metadata.get('loc', '?')}  
**Units:** {summary.get('total_units', len(self.units))} ({summary.get('classes', 0)} classes, {summary.get('functions', 0)} functions)  
**High-Risk Units:** {summary.get('high_risk_units', 0)}  
**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

## 🎯 Your Task

Analyze each code unit below and provide structured insights:

### 1. Design Patterns
Identify design patterns (Visitor, Factory, Strategy, Observer, Singleton, Repository, etc.)
- What patterns does this unit implement?
- Evidence from structure/naming/patterns?

### 2. Anti-Patterns
Identify design problems (God Class, God Method, Tight Coupling, Feature Envy, etc.)
- What design problems exist?
- Severity (High/Medium/Low)?

### 3. Security Risks
Identify vulnerabilities (SQL Injection, Path Traversal, Command Injection, Data Exposure, etc.)
- Based on patterns and calls (open, execute, eval, etc.)?
- Severity and location?

### 4. Hardening Suggestions
Suggest improvements (input validation, error handling, parameterized queries, etc.)
- Priority (P0-Critical, P1-High, P2-Medium, P3-Low)?
- Effort (Low/Medium/High)?

### 5. Feature Ideas
Suggest enhancements (caching, async, monitoring, etc.)
- Effort and impact?

---

## 📋 Code Units to Analyze

"""
        
        # Add each unit
        for i, unit in enumerate(self.units, 1):
            prompt += f"\n{'='*60}\n"
            prompt += f"## Unit {i}/{len(self.units)}\n\n"
            prompt += self.build_unit_summary(unit)
            prompt += f"\n\n---"
        
        # Add output format
        prompt += f"""

## 📝 Output Format

For EACH unit, provide analysis in this exact JSON format:

```json
{{
  "units": [
    {{
      "name": "ClassName",
      "design_patterns": [
        {{"name": "Visitor", "evidence": "ast.NodeVisitor subclass", "confidence": 0.95}}
      ],
      "anti_patterns": [
        {{"name": "God Class", "severity": "High", "evidence": "30 methods, mixed responsibilities"}}
      ],
      "security_risks": [
        {{"risk": "SQL Injection", "severity": "Medium", "location": "execute() calls", "evidence": "No parameterized queries"}}
      ],
      "hardening": [
        {{"suggestion": "Add try/except around DB ops", "priority": "P0", "effort": "Low"}}
      ],
      "feature_ideas": [
        {{"idea": "Add caching for repeated analysis", "effort": "Medium", "impact": "High"}}
      ]
    }}
  ]
}}
```

## ✅ Guidelines

1. **Be specific** - Reference actual patterns, calls, and risks from the unit summary
2. **Evidence-based** - Don't hallucinate; use provided information only
3. **Prioritize ruthlessly** - P0 only for critical issues
4. **Skip units with no insights** - Return empty arrays if nothing to add
5. **Focus on high-risk units** - Units with `potential_god_class`, `long_method`, etc.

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


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Generate AI enhancement prompt from patterns.json',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python ai_enhancer.py patterns.json
  python ai_enhancer.py patterns.json --output enhancement_prompt.md
  python ai_enhancer.py patterns.json --provider claude  # Optimize for Claude

Workflow:
  1. Generate prompt: python ai_enhancer.py patterns.json
  2. Run with AI: Paste enhancement_prompt.md into Claude/Cursor/GPT
  3. Save AI response as: patterns_enhanced.json
  4. Merge: python ai_enhancer.py --merge patterns.json ai_response.json
        """
    )
    
    parser.add_argument('input_file', type=str,
                        help='Input patterns.json file')
    parser.add_argument('-o', '--output', type=str, default='enhancement_prompt.md',
                        help='Output prompt file (default: enhancement_prompt.md)')
    parser.add_argument('--provider', type=str, default='generic',
                        choices=['generic', 'claude', 'gpt', 'ollama'],
                        help='Target AI provider (adjusts prompt formatting)')
    parser.add_argument('--merge', action='store_true',
                        help='Merge AI response back into patterns.json')
    parser.add_argument('--response', type=str, default=None,
                        help='AI response file (for --merge mode)')
    
    args = parser.parse_args()
    
    # Validate input file
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"❌ File not found: {input_path}")
        sys.exit(1)
    
    # Load input data
    print(f"📄 Loading: {input_path}")
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if args.merge:
        # Merge mode: Combine patterns.json with AI response
        if not args.response:
            print("❌ --response required for --merge mode")
            sys.exit(1)
        
        response_path = Path(args.response)
        if not response_path.exists():
            print(f"❌ Response file not found: {response_path}")
            sys.exit(1)
        
        print(f"🔀 Merging AI response: {response_path}")
        with open(response_path, 'r', encoding='utf-8') as f:
            ai_response = json.load(f)

        # Validate AI response
        print("🔍 Validating AI response...")
        validation_warnings = []
        ai_units = ai_response.get('units', [])
        
        for ai_unit in ai_units:
            name = ai_unit.get('name', 'Unknown')
            fields = ['design_patterns', 'anti_patterns', 'security_risks', 'hardening', 'feature_ideas']
            filled = sum(1 for f in fields if ai_unit.get(f) and len(ai_unit[f]) > 0)
            
            if filled == 0 and not ai_unit.get('analysis_notes'):
                validation_warnings.append(f"  ⚠️  {name}: All fields empty, no analysis_notes")
            elif filled < 2:
                validation_warnings.append(f"  ⚠️  {name}: Only {filled}/5 fields filled")
        
        if validation_warnings:
            print(f"\n⚠️  Validation Warnings ({len(validation_warnings)} units):")
            for warning in validation_warnings[:10]:
                print(warning)
            if len(validation_warnings) > 10:
                print(f"  ... and {len(validation_warnings) - 10} more")
            print()

        # Merge AI insights into units
        merged_count = 0
        
        for unit in data.get('units', []):
            for ai_unit in ai_units:
                if unit['name'] == ai_unit['name']:
                    # Merge AI insights
                    unit['design_patterns'] = ai_unit.get('design_patterns', [])
                    unit['anti_patterns'] = ai_unit.get('anti_patterns', [])
                    unit['security_risks'] = ai_unit.get('security_risks', [])
                    unit['hardening'] = ai_unit.get('hardening', [])
                    unit['feature_ideas'] = ai_unit.get('feature_ideas', [])
                    unit['ai_enhanced'] = True
                    unit['ai_merged_at'] = datetime.now().isoformat()
                    merged_count += 1
                    break
        
        # Save merged output
        output_path = input_path.parent / f"{input_path.stem}_enhanced{input_path.suffix}"
        print(f"💾 Saving merged: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        print()
        print(f"✅ Merged {merged_count}/{len(data['units'])} units with AI insights")
        print(f"   Output: {output_path}")
        
    else:
        # Generate prompt mode
        print(f"🤖 Generating enhancement prompt...")
        generator = PromptGenerator(data, provider=args.provider)
        prompt = generator.generate_prompt()
        
        output_path = Path(args.output)
        print(f"💾 Saving: {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(prompt)
        
        print()
        print(f"✅ Enhancement prompt generated: {output_path}")
        print()
        print("📋 Next Steps:")
        print("  1. Open the prompt file in your AI tool (Claude, Cursor, GPT, etc.)")
        print("  2. Get AI response (should be JSON)")
        print("  3. Save response as: ai_response.json")
        print("  4. Merge back: python ai_enhancer.py patterns.json --merge --response ai_response.json")
        print()
        print(f"📊 Units to analyze: {len(data['units'])}")
        print(f"   High-risk units: {data.get('summary', {}).get('high_risk_units', 0)}")


if __name__ == '__main__':
    main()
