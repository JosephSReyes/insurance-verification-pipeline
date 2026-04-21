"""
Field name normalizer - syntactic cleanup only.

Does NOT do semantic mapping or interpretation.
Only cleans field names for consistency.
"""
import re
from typing import Dict, Any


class FieldNormalizer:
    """
    Syntactic field name normalizer.

    Transforms field names to a consistent format:
    - Converts to snake_case
    - Replaces dots with underscores
    - Removes special characters
    - Lowercases everything

    Does NOT:
    - Map to canonical schema
    - Interpret semantic meaning
    - Make assumptions about field purpose
    """

    def __init__(self):
        pass

    def normalize_field_name(self, field_name: str) -> str:
        """
        Normalize a field name syntactically.

        Examples:
            - "patientFirstName" → "patient_first_name"
            - "policies.reference_id" → "policies_reference_id"
            - "PATIENT.FIRST.NAME" → "patient_first_name"
            - "patient_first_name" → "patient_first_name" (no change)
            - "plan-policies.group_number" → "plan_policies_group_number"

        Args:
            field_name: Original field name

        Returns:
            Normalized field name (snake_case, no dots, no special chars)
        """
        if not field_name:
            return field_name

        # Replace dots with underscores
        normalized = field_name.replace('.', '_')

        # Replace hyphens with underscores
        normalized = normalized.replace('-', '_')

        # Convert camelCase to snake_case
        # Insert underscore before uppercase letters (except at start)
        normalized = re.sub(r'(?<!^)(?=[A-Z])', '_', normalized)

        # Lowercase everything
        normalized = normalized.lower()

        # Remove any remaining special characters (keep only alphanumeric and underscore)
        normalized = re.sub(r'[^a-z0-9_]', '', normalized)

        # Remove duplicate underscores
        normalized = re.sub(r'_+', '_', normalized)

        # Remove leading/trailing underscores
        normalized = normalized.strip('_')

        return normalized

    def normalize_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize a single extracted field entry.

        Replaces the 'field' key value with the normalized field name.
        All other fields remain unchanged.

        Args:
            entry: Extracted field entry dict

        Returns:
            Entry with normalized field name
        """
        result = entry.copy()

        original_field = entry.get('field', '')
        result['field'] = self.normalize_field_name(original_field)

        return result
