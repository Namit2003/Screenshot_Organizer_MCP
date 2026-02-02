# Screenshot Organizer MCP Server

Automated screenshot intake and organization with OCR-based content detection and intelligent categorization.

## Features

- **Auto-categorization**: Detects source application (code, terminal, browser, documents, design, communication)
- **OCR-powered**: Extracts text from screenshots using Tesseract
- **Smart naming**: Generates descriptive filenames from timestamp and content
- **Searchable**: Find screenshots by OCR text content
- **Batch processing**: Organize multiple screenshots at once

## LLM Compatibility

This MCP server works with **any MCP-compatible LLM client**, not just Claude Desktop. You can use:
- **Cloud LLMs**: Claude, GPT-4, Gemini, etc.
- **Local LLMs**: Ollama, LM Studio, llama.cpp, or any locally hosted model
- **Custom setups**: Any client that implements the MCP protocol

Simply configure your preferred LLM client to connect to the MCP gateway.

## Architecture
```
┌─────────────────┐
│ Claude Desktop  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  MCP Gateway    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────┐
│ Screenshot Organizer Server │
│  - scan_screenshots         │
│  - analyze_screenshot       │
│  - organize_screenshot      │
│  - batch_organize           │
│  - list_categories          │
│  - search_screenshots       │
└────────┬────────────────────┘
         │
         ├─────────────────┐
         ▼                 ▼
   ┌──────────┐    ┌──────────────┐
   │Tesseract │    │ File System  │
   │   OCR    │    │ ~/Pictures/  │
   └──────────┘    │ Screenshots/ │
                   └──────────────┘
```

## Installation

### Prerequisites

- Docker Desktop with MCP Toolkit enabled
- Docker MCP CLI plugin
- macOS (configured for ~/Pictures/Screenshots)

### Setup

1. **Clone and build**
```bash
git clone <repository-url>
cd screenshot-mcp-server
docker build -t screenshot-mcp-server .
```

2. **Create custom catalog**
```bash
mkdir -p ~/.docker/mcp/catalogs
nano ~/.docker/mcp/catalogs/custom.yaml
```

Add (replace `YOUR_USERNAME`):
```yaml
version: 2
name: custom
displayName: Custom MCP Servers
registry:
  screenshot:
    description: "Automated screenshot intake and organization with OCR"
    title: "Screenshot Organizer"
    type: server
    dateAdded: "2025-02-02T00:00:00Z"
    image: screenshot-mcp-server:latest
    ref: ""
    volumes:
      - /Users/YOUR_USERNAME/Pictures/Screenshots:/screenshots
    tools:
      - name: scan_screenshots
      - name: analyze_screenshot
      - name: organize_screenshot
      - name: batch_organize
      - name: list_categories
      - name: search_screenshots
    metadata:
      category: automation
      tags:
        - screenshots
        - ocr
        - organization
      license: MIT
      owner: local
```

3. **Update registry**
```bash
nano ~/.docker/mcp/registry.yaml
```

Add under `registry:` key:
```yaml
registry:
  screenshot:
    ref: ""
```

4. **Configure Claude Desktop**

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "mcp-toolkit-gateway": {
      "command": "docker",
      "args": [
        "run", "-i", "--rm",
        "-v", "/var/run/docker.sock:/var/run/docker.sock",
        "-v", "/Users/YOUR_USERNAME/.docker/mcp:/mcp",
        "docker/mcp-gateway",
        "--catalog=/mcp/catalogs/docker-mcp.yaml",
        "--catalog=/mcp/catalogs/custom.yaml",
        "--config=/mcp/config.yaml",
        "--registry=/mcp/registry.yaml",
        "--tools-config=/mcp/tools.yaml",
        "--transport=stdio"
      ]
    }
  }
}
```

5. **Restart Claude Desktop**

## Usage

### In Claude Desktop

- "Scan my screenshots folder"
- "Analyze the screenshot called 'Screen Shot 2025-02-02.png'"
- "Organize all my recent screenshots"
- "Search my screenshots for 'error message'"
- "Show me all categories"

### File Organization

Screenshots are organized into:
```
~/Pictures/Screenshots/Organized/
├── code/
├── terminal/
├── browser/
├── documents/
├── design/
├── communication/
└── general/
```

Filename format: `YYYY-MM-DD_HH-MM-SS_category_description.png`

Example: `2025-02-02_14-30-45_code_python_function.png`

## Tools

| Tool | Description |
|------|-------------|
| `scan_screenshots` | List unprocessed screenshots |
| `analyze_screenshot` | Preview OCR and categorization |
| `organize_screenshot` | Move and rename single file |
| `batch_organize` | Process multiple files |
| `list_categories` | View organization structure |
| `search_screenshots` | Find by content or filename |

## Categories

Auto-detected based on OCR keywords:

- **code**: Programming editors, IDEs
- **terminal**: Command line interfaces
- **browser**: Web pages, online content
- **documents**: PDFs, document editors
- **design**: Creative applications
- **communication**: Messaging, email
- **general**: Fallback category

## Development

### Local Testing
```bash
echo '{"jsonrpc":"2.0","method":"tools/list","id":1}' | \
  docker run -i --rm \
  -v /Users/YOUR_USERNAME/Pictures/Screenshots:/screenshots \
  screenshot-mcp-server
```

### Add Custom Categories

Edit `screenshot_server.py`:
```python
CATEGORY_KEYWORDS = {
    "video": ["premiere", "final cut", "timeline"],
    # ... add more
}
```

Rebuild: `docker build -t screenshot-mcp-server .`

## Troubleshooting

**Tools not appearing**
- Verify image: `docker images | grep screenshot`
- Check catalog in `~/.docker/mcp/catalogs/custom.yaml`
- Restart Claude Desktop completely

**Screenshots not found**
- Verify path: `ls ~/Pictures/Screenshots`
- Check volume mount matches your username
- Ensure Docker has file sharing access

**OCR not working**
- Test: `docker run -it screenshot-mcp-server tesseract --version`
- Rebuild if needed: `docker build -t screenshot-mcp-server .`

## License

MIT