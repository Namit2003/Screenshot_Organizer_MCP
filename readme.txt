# Screenshot Organizer MCP Server

A Model Context Protocol (MCP) server that provides automated screenshot intake and organization with OCR capabilities.

## Purpose

This MCP server helps you automatically organize screenshots by:
- Scanning your screenshot folder for new images
- Using OCR to extract text content from screenshots
- Auto-detecting the source application context (code editors, browsers, terminals, etc.)
- Generating meaningful filenames based on content and timestamp
- Organizing files into structured category folders
- Making screenshots searchable by content

## Features

### Current Implementation

- **`scan_screenshots`** - Scan the screenshot directory and list unprocessed screenshots
- **`analyze_screenshot`** - Analyze a single screenshot using OCR and metadata to suggest category and filename
- **`organize_screenshot`** - Move and rename a screenshot to its category folder with auto-generated filename
- **`batch_organize`** - Process multiple screenshots at once with auto-detection
- **`list_categories`** - View all existing category folders and file counts
- **`search_screenshots`** - Search organized screenshots by text content or filename

### Auto-Detection Categories

The server automatically detects these categories based on OCR content:
- **code** - Code editors, IDEs, programming content
- **terminal** - Command line interfaces, shell sessions
- **browser** - Web pages, online content
- **documents** - PDF viewers, document editors
- **design** - Design tools, creative applications
- **communication** - Messaging apps, email clients
- **general** - Fallback for unclassified screenshots

### Filename Format

Generated filenames follow this pattern:
```
YYYY-MM-DD_HH-MM-SS_category_description.png
```

Example: `2025-02-02_14-30-45_code_python_function_definition.png`

## Prerequisites

- Docker Desktop with MCP Toolkit enabled
- Docker MCP CLI plugin (`docker mcp` command)
- macOS system (configured for ~/Pictures/Screenshots)
- Screenshots saved to ~/Pictures/Screenshots

## Installation

See the step-by-step instructions provided with the files.

## Usage Examples

In Claude Desktop, you can ask:

- "Scan my screenshots folder and show me what's there"
- "Analyze the screenshot called 'Screen Shot 2025-02-02 at 2.30.45 PM.png'"
- "Organize all my recent screenshots"
- "Move 'Screen Shot 2025-02-02.png' to the code category"
- "Search my screenshots for 'python function'"
- "Show me all categories and how many screenshots are in each"
- "Organize the last 5 screenshots automatically"

### Tool-Specific Examples

**scan_screenshots**
- Manual trigger: Tell Claude "scan my screenshots"
- With custom directory: "scan screenshots from ~/Desktop"
- Limit results: "scan the 20 most recent screenshots"

**analyze_screenshot**
- "Analyze 'Screen Shot 2025-02-02.png' and tell me what category it should go in"
- "What's in my screenshot called 'IMG_1234.png'?"

**organize_screenshot**
- "Organize 'Screen Shot 2025-02-02.png'"
- "Move 'IMG_1234.png' to the browser category"
- "Organize 'test.png' with description 'api_documentation'"

**batch_organize**
- "Organize all my screenshots"
- "Process the 10 most recent screenshots"
- "Batch organize screenshots from ~/Desktop/temp"

**search_screenshots**
- "Search my screenshots for 'docker commands'"
- "Find screenshots containing 'error message'"
- "Search for 'python' in the code category"

## Architecture
```
Claude Desktop → MCP Gateway → Screenshot Organizer Server → Tesseract OCR
                                           ↓
                              ~/Pictures/Screenshots
                              ~/Pictures/Screenshots/Organized/
                                ├── code/
                                ├── terminal/
                                ├── browser/
                                ├── documents/
                                ├── design/
                                ├── communication/
                                └── general/
```

## How It Works

1. **Screenshot Detection**: Server scans ~/Pictures/Screenshots for image files
2. **OCR Processing**: Tesseract extracts text from each screenshot
3. **Category Detection**: Analyzes OCR text against keyword patterns to identify source application
4. **Filename Generation**: Creates descriptive filename from timestamp, category, and content
5. **Organization**: Moves file to appropriate category subfolder in ~/Pictures/Screenshots/Organized/
6. **Searchability**: OCR text is reprocessed during search to find screenshots by content

## Development

### Local Testing
```bash
# Set up test environment
export SCREENSHOT_DIR="~/Pictures/Screenshots"

# Run directly
python screenshot_server.py

# Test MCP protocol
echo '{"jsonrpc":"2.0","method":"tools/list","id":1}' | python screenshot_server.py
```

### Adding New Categories

1. Edit the `CATEGORY_KEYWORDS` dictionary in `screenshot_server.py`
2. Add your category name and associated keywords
3. Rebuild the Docker image

Example:
```python
CATEGORY_KEYWORDS = {
    # ... existing categories ...
    "video": ["premiere", "final cut", "video", "timeline", "playback"],
}
```

### Adding New Tools

1. Add the function to `screenshot_server.py`
2. Decorate with `@mcp.tool()`
3. Use single-line docstring
4. Return formatted string
5. Update the catalog entry with the new tool name
6. Rebuild the Docker image

## Troubleshooting

### Tools Not Appearing

- Verify Docker image built successfully: `docker images | grep screenshot`
- Check catalog and registry files
- Ensure Claude Desktop config includes custom catalog
- Restart Claude Desktop completely

### OCR Not Working

- Verify Tesseract is installed in container: `docker run -it screenshot-mcp-server tesseract --version`
- Check image quality (low resolution images produce poor OCR results)
- Ensure screenshots are in supported formats (PNG, JPG, etc.)

### Screenshots Not Found

- Verify directory path: ~/Pictures/Screenshots exists
- Check Docker volume mounting (see installation instructions)
- Ensure files have correct permissions

### Wrong Categories

- OCR may not detect application context if text is unclear
- Manually specify category when organizing: use category parameter
- Add custom keywords to CATEGORY_KEYWORDS dictionary

## Volume Mounting

The server needs access to your Screenshots folder. This is configured in the catalog entry:
```yaml
volumes:
  - /Users/YOUR_USERNAME/Pictures/Screenshots:/screenshots
```

Make sure to replace YOUR_USERNAME with your actual macOS username.

## Security Considerations

- Server runs as non-root user (mcpuser)
- Only accesses specified screenshot directories
- No external API calls or network access
- All processing done locally
- OCR data not logged or stored

## Customization

You can customize:
- Source directory (default: ~/Pictures/Screenshots)
- Destination directory (default: ~/Pictures/Screenshots/Organized)
- Category keywords
- Filename format
- OCR language (default: English)

## Performance Notes

- OCR processing takes 1-3 seconds per screenshot
- Batch operations process files sequentially
- Large batches (50+ screenshots) may take several minutes
- Image quality affects OCR accuracy and speed

## License

MIT License