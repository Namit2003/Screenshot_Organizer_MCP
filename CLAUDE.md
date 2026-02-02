# Screenshot Organizer MCP Server - Implementation Details

## Overview

This MCP server provides automated screenshot organization with OCR-based content detection and intelligent categorization.

## Core Components

### 1. OCR Engine
- **Technology**: Tesseract OCR
- **Purpose**: Extract text from screenshots for analysis
- **Configuration**: English language, default settings
- **Performance**: ~1-3 seconds per image

### 2. Category Detection
- **Method**: Keyword matching against OCR text
- **Categories**: code, terminal, browser, documents, design, communication, general
- **Algorithm**: Score-based matching, highest score wins
- **Extensibility**: Easy to add new categories via CATEGORY_KEYWORDS dict

### 3. Metadata Extraction
- **Sources**: File system timestamps, EXIF data (if available)
- **Usage**: Filename generation, file organization
- **Fallback**: Uses modification time if creation time unavailable

### 4. Filename Generation
- **Format**: `YYYY-MM-DD_HH-MM-SS_category_description.ext`
- **Timestamp**: From file creation/modification time
- **Description**: Generated from first meaningful OCR text line
- **Sanitization**: Removes special characters, limits length to 30 chars

## Tool Descriptions

### scan_screenshots
**Purpose**: Discovery tool - shows what screenshots are available for processing

**Parameters**:
- `source_dir`: Optional custom directory (default: ~/Pictures/Screenshots)
- `limit`: Max number of files to return (default: 10)

**Returns**: List of files with names, sizes, and timestamps

**Use Case**: "Show me my recent screenshots so I can decide which to organize"

### analyze_screenshot
**Purpose**: Preview tool - analyze without moving/renaming

**Parameters**:
- `filename`: Name of screenshot file (required)
- `source_dir`: Optional custom directory

**Returns**: 
- Metadata (format, size, creation date)
- OCR text preview (first 200 chars)
- Suggested category
- Suggested new filename

**Use Case**: "What would this screenshot be categorized as before I organize it?"

### organize_screenshot
**Purpose**: Primary action tool - move and rename single file

**Parameters**:
- `filename`: Name of screenshot file (required)
- `category`: Optional manual category override
- `custom_description`: Optional manual description override
- `source_dir`: Optional source directory
- `dest_dir`: Optional destination directory

**Returns**: Confirmation with old and new paths

**Use Case**: "Organize this specific screenshot" or "Move this to the code category"

### batch_organize
**Purpose**: Bulk action tool - process multiple files automatically

**Parameters**:
- `source_dir`: Optional source directory
- `dest_dir`: Optional destination directory
- `limit`: Max files to process (default: 10)
- `auto_approve`: Reserved for future use (currently unused)

**Returns**: Summary with success/error counts and details

**Use Case**: "Organize all my recent screenshots automatically"

### list_categories
**Purpose**: Status tool - view organization structure

**Parameters**:
- `dest_dir`: Optional organized screenshots directory

**Returns**: List of categories with file counts

**Use Case**: "Show me what categories exist and how organized my screenshots are"

### search_screenshots
**Purpose**: Retrieval tool - find screenshots by content

**Parameters**:
- `query`: Search term (required)
- `category`: Optional category filter
- `dest_dir`: Optional organized screenshots directory

**Returns**: List of matching files with match type (filename or content)

**Use Case**: "Find my screenshot that had the error message about database connection"

## Implementation Guidelines for LLM

### When User Says "Organize my screenshots"

1. First run `scan_screenshots` to see what's available
2. Show user the list and ask if they want to proceed
3. Run `batch_organize` with appropriate limit
4. Show results summary

### When User Says "What's in this screenshot?"

1. Run `analyze_screenshot` with the filename
2. Present the OCR text and suggested categorization
3. Offer to organize it if user approves

### When User Says "Find screenshots about X"

1. Run `search_screenshots` with query
2. If results found, show list
3. Offer to show more details about specific results

### When User Uploads a Screenshot

1. Note that uploaded screenshots are in /mnt/user-data/uploads, not the monitored directory
2. Suggest either:
   - Copying it to the screenshots folder first
   - Using the uploaded file path directly (less common)

### Error Handling

- If directory not found: Suggest checking path or creating it
- If OCR fails: Explain image quality issues or suggest manual categorization
- If file already exists: Offer to use different description or skip

### Best Practices

1. Always show users what will happen before batch operations
2. Provide clear feedback on success/failure
3. Suggest next actions (e.g., "Would you like to search these organized files?")
4. Handle edge cases gracefully (empty folders, no text in image, etc.)

## Technical Constraints

### Docker Volume Requirements

The container needs access to the macOS screenshots folder. This requires volume mounting:
```yaml
volumes:
  - /Users/USERNAME/Pictures/Screenshots:/screenshots
```

The server code uses `os.path.expanduser()` which won't work correctly inside Docker. The catalog entry handles this by mounting the actual path.

### Tesseract Installation

Tesseract must be installed at container build time (handled in Dockerfile). The Python bindings (pytesseract) wrap the system command.

### File System Operations

All file operations use `shutil.move()` which is atomic on the same filesystem but may fail across filesystems. Since source and destination are both under ~/Pictures/Screenshots, this should work reliably.

### OCR Performance

- Processing time scales linearly with image count
- High-resolution images take longer
- Batch operations are sequential (could be parallelized in future)

## Future Enhancements

Potential improvements (not currently implemented):

1. **Parallel Processing**: Use asyncio for concurrent OCR
2. **ML Classification**: Train model on user's organization patterns
3. **Duplicate Detection**: Perceptual hashing to find similar screenshots
4. **Auto-cleanup**: Delete old/unorganized screenshots after X days
5. **Cloud Backup**: Optional upload to cloud storage
6. **Custom Rules**: User-defined organization rules
7. **Undo**: Keep history of moves for reversal
8. **Preview**: Generate thumbnails for faster browsing

## Category Keyword Tuning

To improve category detection accuracy, tune the CATEGORY_KEYWORDS based on user feedback:
```python
# Add more specific keywords
CATEGORY_KEYWORDS = {
    "code": [
        # Language keywords
        "def ", "function", "class ", "import ",
        # Editor UI
        "line 1", "line 10", "untitled",
        # Common patterns
        "//", "/*", "{", "}"
    ],
}
```

## Testing Recommendations

When testing the server:

1. Create test screenshots with clear text
2. Test each category type
3. Verify filename sanitization with special characters
4. Test with empty/minimal text images
5. Test with very long filenames
6. Verify search functionality after organization
7. Test error cases (missing directories, permissions, etc.)

## Maintenance

Regular maintenance tasks:

1. Monitor organized folder size
2. Review miscategorized screenshots and adjust keywords
3. Clean up "general" category periodically
4. Update Tesseract if accuracy improves
5. Backup organized screenshots regularly