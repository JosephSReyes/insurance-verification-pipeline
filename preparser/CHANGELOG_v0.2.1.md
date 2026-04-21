# Changelog - v0.2.1

## Summary
Fixed Docling processing to output complete markdown documents instead of fragmented chunks, preserving table structure and semantic coherence.

## Changes Made

### 1. Modified `preparser/core.py`

#### Removed Chunking from Docling Processing
**File:** `preparser/core.py:326-374`

**Before:**
- Used Docling's HybridChunker to split documents into multiple chunks
- Each chunk written as separate markdown file (e.g., `file_chunk_0.md`, `file_chunk_1.md`, etc.)
- Result: 2,018-line document split into 59 fragments

**After:**
- Converts document to complete markdown using `export_to_markdown()`
- Writes single markdown file per input document
- Result: One coherent markdown file preserving all structure

**Code change:**
```python
# OLD (removed):
chunker = HybridChunker()
chunk_iter = chunker.chunk(dl_doc=conversion_result.document)
chunks = list(chunk_iter)

for idx, chunk in enumerate(chunks):
    chunk_text = chunk.text
    chunk_filename = file_path.stem + f"_chunk_{idx}"
    writer.write_markdown_from_docling(chunk_text, chunk_path)

# NEW:
markdown_content = conversion_result.document.export_to_markdown()
writer.write_markdown_from_docling(markdown_content, file_path)
```

#### Removed HybridChunker Import
**File:** `preparser/core.py:17-21`

**Before:**
```python
from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
```

**After:**
```python
from docling.document_converter import DocumentConverter
```

### 2. Updated Documentation

#### README.md
- Added "What's New in v0.2.1" section explaining the change
- Added "Docling Processing" section to Quick Start examples
- Added explanation of why chunking was removed
- Documented new Docling behavior in file type handlers section

### 3. Analysis Documents Created

#### ChunkingAnalysis.md
- Comprehensive analysis of chunking quality issues
- Specific examples of problematic chunks
- Root cause explanation
- Recommendations (implemented in this release)

## Problem Solved

### Issue
Docling's HybridChunker was splitting documents without respecting:
- Markdown table boundaries
- Section completeness
- Related data groupings
- Semantic document structure

### Impact
Created unusable fragments for LLM consumption:
- Table headers separated from data rows
- Coverage percentages disconnected from service names
- Context lost between chunks
- Poor retrieval results for RAG applications

### Example of Problem
**Chunk 10 (before fix):**
```markdown
Individual = $2,000.00. Maximums - Benefit Period, In Network
Family = N/A...
In Network
Individual
100%
N/A
Prophylaxis
```
*Fragment starts mid-sentence, table structure destroyed*

**Complete Document (after fix):**
```markdown
#### Plan Information

| Type                               | In Network Individual | In Network Family | ...
|------------------------------------|-----------------------|-------------------|
| Maximums - Benefit Period          | $2,000.00            | N/A              |
| Maximums - Benefit Period Remaining| $1,689.00            | N/A              |

#### Benefit Information

| Service      | Coverage | Deductible | ... |
|--------------|----------|------------|-----|
| Prophylaxis  | 100%     | N/A        | ... |
```
*Complete tables with headers and data together*

## Benefits

1. **Preserves Table Structure**: Tables remain intact with headers and data
2. **Maintains Context**: Related information stays together
3. **Better for LLM**: Complete documents provide full context for queries
4. **Simpler Output**: One file per input document instead of dozens of chunks
5. **Improved RAG**: Retrieval returns complete, usable information

## Testing

To test the fix with Docling processing:

```python
from preparser import process_folder, PreParserConfig

config = PreParserConfig.with_docling()

result = process_folder(
    input_dir=r"path/to/patient/files",
    output_dir=r"path/to/outputs",
    config=config
)

# Check outputs/PATIENT_NAME/markdown/ directory
# Should see one .md file per input file (not multiple _chunk_N files)
```

## Migration Notes

### For Existing Users

If you were using Docling processing in v0.2.0:

**Before (v0.2.0):**
- Output: `outputs/patient/markdown/document_chunk_0.md`, `document_chunk_1.md`, etc.
- Result: Many small fragmented files

**After (v0.2.1):**
- Output: `outputs/patient/markdown/document.md`
- Result: One complete markdown file

**Action Required:**
- Update any downstream processing that expects chunked files
- Regenerate outputs if using Docling mode
- LLM applications may need to handle larger documents (but this is beneficial for context)

### For Traditional Handler Users

**No changes required.** Traditional handlers (JSON, XML, PDF, etc.) still use SemanticChunker and output to JSONL format as before. This change only affects Docling processing mode.

## Known Limitations

### Document Size
- Complete documents may be larger than individual chunks
- For very large documents (>50 pages), may exceed LLM context windows
- Future enhancement: Add optional smart chunking for oversized documents

### Current Approach
Most insurance documents are 1-5 pages, well within modern LLM limits:
- Large context LLMs: 128K–200K tokens (~96–150 pages)
- GPT-4 Turbo: 128K tokens (~96 pages)
- Typical insurance doc: 2-3 pages (~6K tokens)

## Future Enhancements

Potential improvements for future versions:

1. **Adaptive Chunking**: Auto-detect document size and chunk only if needed
2. **Smart Markdown Chunker**: If chunking required, use section-aware chunker
3. **Configurable Threshold**: Allow users to set max document size before chunking
4. **Chunk Overlap**: If chunking, add overlapping context between chunks

## Files Modified

- `preparser/core.py` - Main processing logic
- `README.md` - Documentation and examples
- `ChunkingAnalysis.md` - New analysis document
- `CHANGELOG_v0.2.1.md` - This file

## Version Info

- **Version**: 0.2.1
- **Release Date**: 2024-12-24
- **Python Compatibility**: 3.10+
- **Breaking Changes**: None for traditional handlers; Docling output structure changed
