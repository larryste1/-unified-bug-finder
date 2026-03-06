#!/usr/bin/env python3
"""
Tests for AI Response Validator
"""

import pytest
from ai_response_validator import AIResponseValidator, validate_ai_response


class TestAIResponseValidator:
    """Test AI response validation."""
    
    @pytest.fixture
    def validator(self):
        """Create validator instance."""
        return AIResponseValidator()
    
    @pytest.fixture
    def valid_response(self):
        """Create valid AI response."""
        return {
            "units": [
                {
                    "name": "TestClass",
                    "design_patterns": [
                        {"name": "Factory", "evidence": "Creates objects", "confidence": 0.9}
                    ],
                    "anti_patterns": [
                        {"name": "God Class", "severity": "High", "evidence": "Too many methods"}
                    ],
                    "security_risks": [
                        {"risk": "SQL Injection", "severity": "Medium", "location": "db.py", "evidence": "execute() call"}
                    ],
                    "hardening": [
                        {"suggestion": "Add validation", "priority": "P0", "effort": "Low"}
                    ],
                    "feature_ideas": [
                        {"idea": "Add caching", "effort": "Medium", "impact": "High"}
                    ]
                }
            ]
        }
    
    def test_validator_initialization(self, validator):
        """Test validator initializes correctly."""
        assert validator.schema is not None
    
    def test_valid_response(self, validator, valid_response):
        """Test validation of valid response."""
        is_valid, errors = validator.validate(valid_response)
        assert is_valid
        assert len(errors) == 0
    
    def test_invalid_confidence(self, validator):
        """Test validation catches invalid confidence."""
        invalid_response = {
            "units": [
                {
                    "name": "Test",
                    "design_patterns": [
                        {"name": "Test", "evidence": "Test", "confidence": 1.5}  # Invalid >1
                    ]
                }
            ]
        }
        is_valid, errors = validator.validate(invalid_response)
        assert not is_valid
        assert any("confidence" in e for e in errors)
    
    def test_convenience_function(self, valid_response):
        """Test convenience function."""
        is_valid, errors = validate_ai_response(valid_response)
        assert is_valid


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
