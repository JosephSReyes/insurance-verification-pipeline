"""
Maps raw field names to semantic field names for consistency.
"""
import re


class FieldMapper:
    """
    Maps raw field keys to standardized semantic field names.

    Handles various naming conventions and creates consistent output field names.
    """

    # Explicit mappings for common fields
    FIELD_MAPPINGS = {
        # Patient information
        'firstName': 'patient_first_name',
        'lastName': 'patient_last_name',
        'dateOfBirth': 'patient_date_of_birth',
        'subscriberId': 'patient_subscriber_id',
        'memberStatus': 'patient_member_status',

        # Subscriber information
        'subscriberFirstName': 'subscriber_first_name',
        'subscriberLastName': 'subscriber_last_name',

        # Plan information
        'groupNumber': 'plan_group_number',
        'groupName': 'plan_group_name',
        'planName': 'plan_name',
        'planPeriodBeginDate': 'plan_period_begin_date',
        'planPeriodEndDate': 'plan_period_end_date',
        'enrollmentDate': 'plan_enrollment_date',
        'section': 'plan_section',
        'policyType': 'plan_policy_type',
        'status': 'plan_status',
        'effectiveDate': 'plan_effective_date',
        'cancelDate': 'plan_cancel_date',

        # Provider/Insurance information
        'corpEntity': 'insurance_corp_entity',
        'corpCode': 'insurance_corp_code',
        'dentalSystem': 'insurance_dental_system',
        'referenceId': 'insurance_reference_id',

        # Benefits and coverage
        'deductible': 'benefit_deductible',
        'coinsurance': 'benefit_coinsurance',
        'maximum': 'benefit_maximum',
        'coverage': 'benefit_coverage',
        'preventive': 'benefit_preventive',
        'basic': 'benefit_basic',
        'major': 'benefit_major',
        'orthodontia': 'benefit_orthodontia',
    }

    # Category prefixes for fields
    CATEGORY_KEYWORDS = {
        'patient': ['member', 'patient', 'person'],
        'subscriber': ['subscriber'],
        'plan': ['plan', 'policy', 'group'],
        'insurance': ['provider', 'carrier', 'insurance', 'corp'],
        'benefit': ['benefit', 'coverage', 'deductible', 'coinsurance', 'maximum', 'limit'],
        'procedure': ['procedure', 'service', 'treatment'],
    }

    @staticmethod
    def map_field_name(raw_key: str) -> str:
        """
        Map a raw field key to a semantic field name.

        Args:
            raw_key: Raw field key from parsed data

        Returns:
            Standardized semantic field name
        """
        # Check explicit mappings first
        if raw_key in FieldMapper.FIELD_MAPPINGS:
            return FieldMapper.FIELD_MAPPINGS[raw_key]

        # Handle array notation (e.g., "[0].firstName" -> "firstName")
        clean_key = re.sub(r'^\[\d+\]\.', '', raw_key)
        clean_key = re.sub(r'\[\d+\]', '', clean_key)

        # Check cleaned key in mappings
        if clean_key in FieldMapper.FIELD_MAPPINGS:
            return FieldMapper.FIELD_MAPPINGS[clean_key]

        # Infer category from keywords
        category = FieldMapper._infer_category(clean_key)

        # Convert camelCase to snake_case
        snake_case = FieldMapper._camel_to_snake(clean_key)

        # Add category prefix if we found one
        if category:
            return f"{category}_{snake_case}"

        return snake_case

    @staticmethod
    def _infer_category(key: str) -> str:
        """
        Infer the category of a field based on keywords.

        Args:
            key: Field key to categorize

        Returns:
            Category name or empty string if not found
        """
        key_lower = key.lower()

        for category, keywords in FieldMapper.CATEGORY_KEYWORDS.items():
            for keyword in keywords:
                if keyword in key_lower:
                    return category

        return ''

    @staticmethod
    def _camel_to_snake(name: str) -> str:
        """
        Convert camelCase to snake_case.

        Args:
            name: camelCase string

        Returns:
            snake_case string
        """
        # Insert underscore before uppercase letters
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
        # Insert underscore before uppercase letters followed by lowercase
        s2 = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1)
        return s2.lower()
