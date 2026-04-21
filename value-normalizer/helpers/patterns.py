"""
Compiled regex patterns and field name matchers.

Centralized pattern definitions to avoid recompilation.
"""
import re


# Field name patterns (compiled regex) - case insensitive matching
# Priority order: date, phone, numeric, currency, boolean, name, id, address
FIELD_PATTERNS = {
    'date': re.compile(r'.*(date|dob|birth|expire|effective|term|period|when|created|updated).*', re.IGNORECASE),
    'phone': re.compile(r'.*(phone|mobile|cell|tel|fax|contact).*', re.IGNORECASE),
    'numeric': re.compile(r'.*(age|count|limit|maximum|minimum|max|min|length|occurrences|remaining|used).*', re.IGNORECASE),
    'currency': re.compile(r'.*(amount|price|cost|fee|premium|rate|payment|balance|deductible|coinsurance|copay).*', re.IGNORECASE),
    'boolean': re.compile(r'.*(is_|has_|active|enabled|disabled|flag|status).*', re.IGNORECASE),
    'name': re.compile(r'.*(first_name|last_name|middle_name|middle|full_name|provider_name|group_name|company).*', re.IGNORECASE),
    'id': re.compile(r'.*(^id$|_id$|code|number|reference|ssn|npi|group_number|subscriber|section|tooth).*', re.IGNORECASE),
    'address': re.compile(r'.*(address|street|city|state|zip|postal).*', re.IGNORECASE),
}

# Value patterns for type detection
DATE_LIKE_PATTERN = re.compile(r'\d{1,4}[-/\.]\d{1,2}[-/\.]\d{1,4}|\d{8}|[A-Za-z]+\s+\d{1,2},?\s+\d{4}')
PHONE_LIKE_PATTERN = re.compile(r'[\d\s\-\.\(\)]+')
CURRENCY_LIKE_PATTERN = re.compile(r'[\$€£¥]?\s*\d+[,\.]?\d*')
PERCENT_LIKE_PATTERN = re.compile(r'\d+\.?\d*\s*%')

# Null value representations (whitespace-only values are handled by _normalize_whitespace)
NULL_VALUES = {
    '', 'n/a', 'na', 'none', 'null', 'blank', '--', 'unknown',
    'N/A', 'NA', 'None', 'Null', 'BLANK', 'UNKNOWN', 'NULL'
}

# Boolean mappings
TRUE_VALUES = {
    'yes', 'y', '1', 't', 'true', 'active',
    'Yes', 'Y', 'True', 'TRUE', 'YES', 'Active', 'ACTIVE'
}

FALSE_VALUES = {
    'no', 'n', '0', 'f', 'false', 'inactive',
    'No', 'N', 'False', 'FALSE', 'NO', 'Inactive', 'INACTIVE'
}

# Formatting characters to strip from numbers
NUMBER_FORMATTING_CHARS = r'[\-\.\s\(\),]'
CURRENCY_SYMBOLS = r'[\$€£¥]'
PERCENT_SYMBOL = r'%'
