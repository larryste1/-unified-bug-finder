#!/usr/bin/env python3
"""
AI Response Validation Module
Validates AI enhancement responses with jsonschema
"""

import json
from pathlib import Path
from typing import Dict, List, Tuple

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


class AIResponseValidator:
    """Validates AI enhancement responses."""
    
    def __init__(self, schema_file: str = None):
        if schema_file is None:
            schema_file = Path(__file__).parent / 'ai_response_schema.json'
        self.schema_file = Path(schema_file)
        self.schema = None
        self._load_schema()
    
    def _load_schema(self):
        """Load JSON schema."""
        if self.schema_file.exists():
            with open(self.schema_file) as f:
                self.schema = json.load(f)
    
    def validate(self, ai_response: Dict) -> Tuple[bool, List[str]]:
        """
        Validate AI response against schema.
        
        Returns:
            (is_valid, errors)
        """
        errors = []
        
        if not HAS_JSONSCHEMA:
            errors.append("jsonschema not installed (pip install jsonschema)")
            return True, errors  # Skip validation if not installed
        
        if self.schema is None:
            errors.append("Schema not loaded")
            return True, errors
        
        try:
            jsonschema.validate(instance=ai_response, schema=self.schema)
        except jsonschema.ValidationError as e:
            errors.append(f"Schema validation failed: {e.message}")
        
        # Additional custom validation
        self._validate_units(ai_response.get('units', []), errors)
        
        return len(errors) == 0, errors
    
    def _validate_units(self, units: List[Dict], errors: List[str]):
        """Validate individual units."""
        for unit in units:
            name = unit.get('name', 'Unknown')
            
            # Validate confidence scores
            for dp in unit.get('design_patterns', []):
                confidence = dp.get('confidence', 0)
                if not (0 <= confidence <= 1):
                    errors.append(f"{name}: Invalid confidence {confidence}")
            
            # Validate severity values
            for ap in unit.get('anti_patterns', []):
                severity = ap.get('severity', '')
                if severity not in ['High', 'Medium', 'Low']:
                    errors.append(f"{name}: Invalid severity {severity}")
            
            # Validate priority values
            for h in unit.get('hardening', []):
                priority = h.get('priority', '')
                if priority not in ['P0', 'P1', 'P2', 'P3']:
                    errors.append(f"{name}: Invalid priority {priority}")


def validate_ai_response(ai_response: Dict, schema_file: str = None) -> Tuple[bool, List[str]]:
    """Convenience function to validate AI response."""
    validator = AIResponseValidator(schema_file)
    return validator.validate(ai_response)
