#!/usr/bin/env python3
"""
Disagreement Logger - Track AI vs Rule-based analysis disagreements

Purpose:
- Log when AI confidence differs from rule-based detection
- Store counterexamples for model improvement
- Generate reports on rule/AI disagreement patterns

Usage:
    python3 disagreement_logger.py --rule god_class --ai_confidence 0.3 --human_decision tp
    python3 disagreement_logger.py --report  # Generate disagreement report
"""

import json
import argparse
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import defaultdict


class DisagreementLogger:
    """Track and analyze disagreements between AI and rule-based analysis."""

    def __init__(self, db_path: str = None):
        self.db_path = Path(db_path) if db_path else Path("_pynexus_output/disagreements.json")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load_data()

    def _load_data(self) -> Dict[str, Any]:
        """Load existing disagreement data."""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Convert rules_with_most_disagreements back to defaultdict
                    if 'statistics' in data and 'rules_with_most_disagreements' in data['statistics']:
                        data['statistics']['rules_with_most_disagreements'] = defaultdict(
                            int, data['statistics']['rules_with_most_disagreements']
                        )
                    return data
            except (json.JSONDecodeError, IOError):
                pass

        return {
            'disagreements': [],
            'counterexamples': [],
            'statistics': {
                'total_disagreements': 0,
                'ai_overruled_human': 0,
                'human_overruled_ai': 0,
                'rules_with_most_disagreements': defaultdict(int),
            }
        }

    def _save_data(self):
        """Save disagreement data to file."""
        # Convert defaultdict to regular dict for JSON serialization
        self.data['statistics']['rules_with_most_disagreements'] = dict(
            self.data['statistics']['rules_with_most_disagreements']
        )

        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, default=str)

        # Convert back to defaultdict for continued use
        self.data['statistics']['rules_with_most_disagreements'] = defaultdict(
            int, self.data['statistics']['rules_with_most_disagreements']
        )

    def log_disagreement(
        self,
        rule_id: str,
        rule_triggered: bool,
        ai_confidence: float,
        ai_decision: str,
        human_decision: str = None,
        file_path: str = None,
        line_number: int = None,
        code_snippet: str = None,
        reasoning: str = None,
    ) -> Dict[str, Any]:
        """
        Log a disagreement between rule-based and AI analysis.

        Args:
            rule_id: ID of the rule that triggered (or didn't)
            rule_triggered: Whether the rule-based detector triggered
            ai_confidence: AI confidence score (0.0-1.0)
            ai_decision: AI's decision ('positive', 'negative', 'unsure')
            human_decision: Human's final decision ('tp', 'fp', 'ignored')
            file_path: File where the issue was detected
            line_number: Line number of the issue
            code_snippet: Relevant code snippet
            reasoning: AI's reasoning for its decision

        Returns:
            The logged disagreement record
        """
        # Determine if there's a disagreement
        ai_positive = ai_confidence >= 0.5 and ai_decision == 'positive'
        disagreement_type = None

        if rule_triggered and not ai_positive:
            disagreement_type = 'rule_vs_ai'
            self.data['statistics']['rules_with_most_disagreements'][rule_id] += 1
        elif not rule_triggered and ai_positive:
            disagreement_type = 'ai_vs_rule'

        if not disagreement_type and human_decision:
            # Check if human disagreed with either
            if human_decision == 'fp' and rule_triggered:
                disagreement_type = 'human_overruled_rule'
                self.data['statistics']['human_overruled_ai'] += 1
            elif human_decision == 'tp' and not rule_triggered:
                disagreement_type = 'human_overruled_ai'
                self.data['statistics']['ai_overruled_human'] += 1

        if not disagreement_type:
            # No significant disagreement to log
            return None

        record = {
            'id': f"dis_{len(self.data['disagreements']) + 1}",
            'timestamp': datetime.now().isoformat(),
            'type': disagreement_type,
            'rule_id': rule_id,
            'rule_triggered': rule_triggered,
            'ai_confidence': ai_confidence,
            'ai_decision': ai_decision,
            'human_decision': human_decision,
            'location': {
                'file': file_path,
                'line': line_number,
            },
            'code_snippet': code_snippet,
            'reasoning': reasoning,
        }

        self.data['disagreements'].append(record)
        self.data['statistics']['total_disagreements'] += 1

        # If this is a counterexample (human overruled AI/rule), store separately
        if disagreement_type in ['human_overruled_rule', 'human_overruled_ai']:
            counterexample = {
                'rule_id': rule_id,
                'pattern': code_snippet[:200] if code_snippet else '',
                'expected': human_decision,
                'predicted': 'positive' if rule_triggered else 'negative',
                'confidence': ai_confidence,
            }
            self.data['counterexamples'].append(counterexample)

        self._save_data()
        return record

    def get_disagreements_by_rule(self, rule_id: str = None) -> List[Dict[str, Any]]:
        """Get disagreements filtered by rule ID."""
        if rule_id:
            return [d for d in self.data['disagreements'] if d['rule_id'] == rule_id]
        return self.data['disagreements']

    def get_counterexamples(self, rule_id: str = None) -> List[Dict[str, Any]]:
        """Get counterexamples for model retraining."""
        if rule_id:
            return [c for c in self.data['counterexamples'] if c['rule_id'] == rule_id]
        return self.data['counterexamples']

    def generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive disagreement report."""
        stats = self.data['statistics']

        # Calculate disagreement rate by rule
        rule_stats = defaultdict(lambda: {'total': 0, 'disagreements': 0})
        for d in self.data['disagreements']:
            rule_stats[d['rule_id']]['disagreements'] += 1

        # Get top disagreeing rules
        top_disagreeing = sorted(
            stats['rules_with_most_disagreements'].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]

        # Calculate disagreement types distribution
        type_distribution = defaultdict(int)
        for d in self.data['disagreements']:
            type_distribution[d['type']] += 1

        report = {
            'generated_at': datetime.now().isoformat(),
            'summary': {
                'total_disagreements': stats['total_disagreements'],
                'total_counterexamples': len(self.data['counterexamples']),
                'ai_overruled_human': stats['ai_overruled_human'],
                'human_overruled_ai': stats['human_overruled_ai'],
            },
            'type_distribution': dict(type_distribution),
            'top_disagreeing_rules': [
                {'rule_id': rule, 'count': count}
                for rule, count in top_disagreeing
            ],
            'recent_disagreements': self.data['disagreements'][-10:],
            'recommendations': self._generate_recommendations(top_disagreeing),
        }

        return report

    def _generate_recommendations(self, top_disagreeing: List[tuple]) -> List[str]:
        """Generate recommendations based on disagreement patterns."""
        recommendations = []

        if not top_disagreeing:
            return ["No significant disagreement patterns detected."]

        # Check for rules with high disagreement rates
        for rule_id, count in top_disagreeing[:3]:
            if count >= 5:
                recommendations.append(
                    f"Rule '{rule_id}' has {count} disagreements - consider reviewing its logic"
                )

        # Check for high human override rate
        if self.data['statistics']['human_overruled_ai'] > 10:
            recommendations.append(
                "High human override rate - AI confidence thresholds may need adjustment"
            )

        if not recommendations:
            recommendations.append("Disagreement patterns are within acceptable limits")

        return recommendations


def main():
    parser = argparse.ArgumentParser(
        description='Track AI vs Rule-based analysis disagreements',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Log a disagreement
  python3 disagreement_logger.py --rule god_class --rule-triggered --ai-confidence 0.3 --ai-decision negative --human tp

  # Log human override
  python3 disagreement_logger.py --rule security_pattern --rule-triggered --ai-confidence 0.8 --human fp --file script.py --line 45

  # Generate report
  python3 disagreement_logger.py --report

  # Get counterexamples for ML training
  python3 disagreement_logger.py --counterexamples --output ml_training.json
        """
    )

    parser.add_argument('--rule', type=str, help='Rule ID that triggered')
    parser.add_argument('--rule-triggered', action='store_true', help='Whether rule triggered')
    parser.add_argument('--ai-confidence', type=float, help='AI confidence score (0.0-1.0)')
    parser.add_argument('--ai-decision', type=str, choices=['positive', 'negative', 'unsure'],
                       help='AI decision')
    parser.add_argument('--human', type=str, choices=['tp', 'fp', 'ignored'],
                       help='Human decision')
    parser.add_argument('--file', type=str, help='File path')
    parser.add_argument('--line', type=int, help='Line number')
    parser.add_argument('--snippet', type=str, help='Code snippet')
    parser.add_argument('--reasoning', type=str, help='AI reasoning')

    parser.add_argument('--report', action='store_true', help='Generate disagreement report')
    parser.add_argument('--counterexamples', action='store_true',
                       help='Export counterexamples for ML training')
    parser.add_argument('--output', type=str, help='Output file path')
    parser.add_argument('--rule-filter', type=str, help='Filter by rule ID')

    args = parser.parse_args()

    logger = DisagreementLogger()

    # Log disagreement if all required args provided
    if args.rule and args.ai_confidence is not None and args.ai_decision:
        record = logger.log_disagreement(
            rule_id=args.rule,
            rule_triggered=args.rule_triggered,
            ai_confidence=args.ai_confidence,
            ai_decision=args.ai_decision,
            human_decision=args.human,
            file_path=args.file,
            line_number=args.line,
            code_snippet=args.snippet,
            reasoning=args.reasoning,
        )

        if record:
            print(f"✅ Disagreement logged: {record['id']}")
            print(f"   Type: {record['type']}")
            print(f"   Rule: {record['rule_id']}")
        else:
            print(f"⚠️  No significant disagreement detected")

    # Generate report
    if args.report:
        report = logger.generate_report()

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2)
            print(f"📄 Report saved: {args.output}")
        else:
            print("\n" + "="*60)
            print("📊 Disagreement Report")
            print("="*60)
            print(f"Total Disagreements: {report['summary']['total_disagreements']}")
            print(f"Counterexamples: {report['summary']['total_counterexamples']}")
            print(f"\nType Distribution:")
            for dtype, count in report['type_distribution'].items():
                print(f"  {dtype}: {count}")
            print(f"\nTop Disagreeing Rules:")
            for rule in report['top_disagreeing_rules'][:5]:
                print(f"  {rule['rule_id']}: {rule['count']} disagreements")
            print(f"\nRecommendations:")
            for rec in report['recommendations']:
                print(f"  • {rec}")

    # Export counterexamples
    if args.counterexamples:
        counterexamples = logger.get_counterexamples(args.rule_filter)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(counterexamples, f, indent=2)
            print(f"✅ Exported {len(counterexamples)} counterexamples to {args.output}")
        else:
            print(f"\n📋 Counterexamples ({len(counterexamples)}):")
            for ce in counterexamples[:10]:
                print(f"  Rule: {ce['rule_id']}, Expected: {ce['expected']}, Pattern: {ce['pattern'][:50]}...")


if __name__ == '__main__':
    main()
