#!/usr/bin/env python3
"""
Screenshot Organizer MCP Server - Automated screenshot intake and organization with OCR
"""
import os
import sys
import logging
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
import pytesseract
from PIL import Image, ExifTags
from mcp.server.fastmcp import FastMCP

# Configure logging to stderr
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("screenshot-server")

# Initialize MCP server
mcp = FastMCP("screenshot")

# Default configuration
# These paths are INSIDE the Docker container after volume mounting
DEFAULT_SCREENSHOT_DIR = "/screenshots"
DEFAULT_ORGANIZED_DIR = "/screenshots/Organized"

# Category keywords for auto-detection
CATEGORY_KEYWORDS = {
    "code": ["def ", "function", "class ", "import ", "const ", "var ", "let ", "public ", "private ", "void ", "return", "if (", "for (", "while (", "{", "}", "//", "/*", "*/", "#include", "package"],
    "terminal": ["$", "bash", "zsh", "python", "npm", "git", "docker", "sudo", "chmod", "mkdir", "cd ", "ls ", "cat ", "grep"],
    "browser": ["http://", "https://", "www.", ".com", ".org", ".net", "Search", "Google", "Chrome", "Firefox", "Safari"],
    "documents": ["Page", "Document", "PDF", "Word", "Excel", "PowerPoint", "Slide"],
    "design": ["Layer", "Photoshop", "Illustrator", "Figma", "Sketch", "Canvas", "Artboard"],
    "communication": ["Message", "Email", "Slack", "Discord", "Teams", "Zoom", "Meet"],
}

# === UTILITY FUNCTIONS ===

def extract_metadata(image_path: str) -> Dict:
    """Extract metadata from image file."""
    try:
        img = Image.open(image_path)
        metadata = {
            "format": img.format,
            "size": img.size,
            "mode": img.mode,
            "created": None,
            "modified": None
        }
        
        # Get file timestamps
        stat = os.stat(image_path)
        metadata["created"] = datetime.fromtimestamp(stat.st_birthtime if hasattr(stat, 'st_birthtime') else stat.st_ctime)
        metadata["modified"] = datetime.fromtimestamp(stat.st_mtime)
        
        # Try to get EXIF data
        try:
            exif = img._getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = ExifTags.TAGS.get(tag_id, tag_id)
                    metadata[tag] = value
        except:
            pass
            
        return metadata
    except Exception as e:
        logger.error(f"Error extracting metadata: {e}")
        return {}


def perform_ocr(image_path: str) -> str:
    """Perform OCR on image to extract text."""
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text.strip()
    except Exception as e:
        logger.error(f"OCR error: {e}")
        return ""


def detect_category(ocr_text: str, metadata: Dict) -> str:
    """Detect category based on OCR text and metadata."""
    text_lower = ocr_text.lower()
    
    # Score each category
    scores = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword.lower() in text_lower)
        if score > 0:
            scores[category] = score
    
    # Return category with highest score, or "general" if no match
    if scores:
        return max(scores, key=scores.get)
    return "general"


def generate_description(ocr_text: str, category: str, max_length: int = 30) -> str:
    """Generate a short description from OCR text."""
    if not ocr_text:
        return category
    
    # Clean and truncate text
    lines = [line.strip() for line in ocr_text.split('\n') if line.strip()]
    if not lines:
        return category
    
    # Get first meaningful line
    description = lines[0]
    
    # Remove special characters and limit length
    description = re.sub(r'[^\w\s-]', '', description)
    description = re.sub(r'\s+', '_', description)
    description = description[:max_length]
    
    return description.lower() if description else category


def create_organized_filename(original_path: str, category: str, description: str) -> str:
    """Create organized filename in format YYYY-MM-DD_HH-MM-SS_category_description.ext"""
    # Get file extension
    ext = Path(original_path).suffix
    
    # Get file creation time
    stat = os.stat(original_path)
    created = datetime.fromtimestamp(stat.st_birthtime if hasattr(stat, 'st_birthtime') else stat.st_ctime)
    
    # Format: YYYY-MM-DD_HH-MM-SS_category_description.ext
    timestamp = created.strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"{timestamp}_{category}_{description}{ext}"
    
    return filename


def ensure_category_folder(base_dir: str, category: str) -> str:
    """Ensure category folder exists and return its path."""
    category_path = os.path.join(base_dir, category)
    os.makedirs(category_path, exist_ok=True)
    return category_path


def get_user_categories(base_dir: str) -> List[str]:
    """Get list of existing user-defined categories."""
    try:
        if os.path.exists(base_dir):
            return [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
        return []
    except:
        return []


# === MCP TOOLS ===

@mcp.tool()
async def scan_screenshots(source_dir: str = "", limit: str = "10") -> str:
    """Scan screenshot directory and return list of unprocessed screenshots with basic info."""
    logger.info(f"Scanning screenshots in {source_dir or DEFAULT_SCREENSHOT_DIR}")
    
    scan_dir = source_dir.strip() if source_dir.strip() else DEFAULT_SCREENSHOT_DIR
    scan_dir = os.path.expanduser(scan_dir)
    
    if not os.path.exists(scan_dir):
        return f"❌ Error: Directory not found: {scan_dir}"
    
    try:
        limit_int = int(limit) if limit.strip() else 10
        
        # Get image files
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff'}
        files = []
        
        for file in os.listdir(scan_dir):
            if Path(file).suffix.lower() in image_extensions:
                file_path = os.path.join(scan_dir, file)
                if os.path.isfile(file_path):
                    stat = os.stat(file_path)
                    files.append({
                        'name': file,
                        'path': file_path,
                        'size': stat.st_size,
                        'modified': datetime.fromtimestamp(stat.st_mtime)
                    })
        
        # Sort by modification time (newest first)
        files.sort(key=lambda x: x['modified'], reverse=True)
        files = files[:limit_int]
        
        if not files:
            return f"📁 No screenshot files found in {scan_dir}"
        
        result = f"📊 Found {len(files)} screenshot(s) in {scan_dir}:\n\n"
        for i, file in enumerate(files, 1):
            size_kb = file['size'] / 1024
            result += f"{i}. {file['name']}\n"
            result += f"   Size: {size_kb:.1f} KB | Modified: {file['modified'].strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        return result
        
    except ValueError:
        return f"❌ Error: Invalid limit value: {limit}"
    except Exception as e:
        logger.error(f"Error scanning screenshots: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def analyze_screenshot(filename: str = "", source_dir: str = "") -> str:
    """Analyze a screenshot using OCR and metadata to suggest category and filename."""
    logger.info(f"Analyzing screenshot: {filename}")
    
    if not filename.strip():
        return "❌ Error: Filename is required"
    
    scan_dir = source_dir.strip() if source_dir.strip() else DEFAULT_SCREENSHOT_DIR
    scan_dir = os.path.expanduser(scan_dir)
    file_path = os.path.join(scan_dir, filename.strip())
    
    if not os.path.exists(file_path):
        return f"❌ Error: File not found: {file_path}"
    
    try:
        # Extract metadata
        metadata = extract_metadata(file_path)
        
        # Perform OCR
        ocr_text = perform_ocr(file_path)
        
        # Detect category
        category = detect_category(ocr_text, metadata)
        
        # Generate description
        description = generate_description(ocr_text, category)
        
        # Generate new filename
        new_filename = create_organized_filename(file_path, category, description)
        
        # Format OCR preview (first 200 chars)
        ocr_preview = ocr_text[:200] + "..." if len(ocr_text) > 200 else ocr_text
        
        result = f"🔍 Analysis Results for: {filename}\n\n"
        result += f"📊 Metadata:\n"
        result += f"   Format: {metadata.get('format', 'Unknown')}\n"
        result += f"   Size: {metadata.get('size', 'Unknown')}\n"
        result += f"   Created: {metadata.get('created', 'Unknown')}\n\n"
        result += f"📝 OCR Text Preview:\n{ocr_preview}\n\n"
        result += f"🏷️  Suggested Category: {category}\n"
        result += f"📁 Suggested Filename: {new_filename}\n"
        
        return result
        
    except Exception as e:
        logger.error(f"Error analyzing screenshot: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def organize_screenshot(filename: str = "", category: str = "", custom_description: str = "", source_dir: str = "", dest_dir: str = "") -> str:
    """Organize a screenshot by moving it to category folder with generated filename."""
    logger.info(f"Organizing screenshot: {filename}")
    
    if not filename.strip():
        return "❌ Error: Filename is required"
    
    scan_dir = source_dir.strip() if source_dir.strip() else DEFAULT_SCREENSHOT_DIR
    scan_dir = os.path.expanduser(scan_dir)
    file_path = os.path.join(scan_dir, filename.strip())
    
    if not os.path.exists(file_path):
        return f"❌ Error: File not found: {file_path}"
    
    try:
        # Determine destination base directory
        base_dest = dest_dir.strip() if dest_dir.strip() else DEFAULT_ORGANIZED_DIR
        base_dest = os.path.expanduser(base_dest)
        
        # If category not provided, auto-detect
        if not category.strip():
            metadata = extract_metadata(file_path)
            ocr_text = perform_ocr(file_path)
            detected_category = detect_category(ocr_text, metadata)
            description = custom_description.strip() if custom_description.strip() else generate_description(ocr_text, detected_category)
        else:
            detected_category = category.strip()
            if custom_description.strip():
                description = custom_description.strip()
            else:
                ocr_text = perform_ocr(file_path)
                description = generate_description(ocr_text, detected_category)
        
        # Create category folder
        category_path = ensure_category_folder(base_dest, detected_category)
        
        # Generate new filename
        new_filename = create_organized_filename(file_path, detected_category, description)
        dest_path = os.path.join(category_path, new_filename)
        
        # Check if destination already exists
        if os.path.exists(dest_path):
            return f"⚠️  Warning: File already exists at destination: {dest_path}"
        
        # Move file
        shutil.move(file_path, dest_path)
        
        result = f"✅ Successfully organized screenshot!\n\n"
        result += f"📂 From: {file_path}\n"
        result += f"📁 To: {dest_path}\n"
        result += f"🏷️  Category: {detected_category}\n"
        
        return result
        
    except Exception as e:
        logger.error(f"Error organizing screenshot: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def batch_organize(source_dir: str = "", dest_dir: str = "", limit: str = "10", auto_approve: str = "false") -> str:
    """Batch organize multiple screenshots with auto-detection and organization."""
    logger.info(f"Batch organizing screenshots")
    
    scan_dir = source_dir.strip() if source_dir.strip() else DEFAULT_SCREENSHOT_DIR
    scan_dir = os.path.expanduser(scan_dir)
    
    if not os.path.exists(scan_dir):
        return f"❌ Error: Directory not found: {scan_dir}"
    
    try:
        limit_int = int(limit) if limit.strip() else 10
        auto = auto_approve.strip().lower() == "true"
        
        # Get image files
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff'}
        files = []
        
        for file in os.listdir(scan_dir):
            if Path(file).suffix.lower() in image_extensions:
                file_path = os.path.join(scan_dir, file)
                if os.path.isfile(file_path):
                    files.append(file)
        
        files = files[:limit_int]
        
        if not files:
            return f"📁 No screenshot files found to organize"
        
        base_dest = dest_dir.strip() if dest_dir.strip() else DEFAULT_ORGANIZED_DIR
        base_dest = os.path.expanduser(base_dest)
        
        results = []
        success_count = 0
        error_count = 0
        
        for filename in files:
            file_path = os.path.join(scan_dir, filename)
            
            try:
                # Analyze
                metadata = extract_metadata(file_path)
                ocr_text = perform_ocr(file_path)
                category = detect_category(ocr_text, metadata)
                description = generate_description(ocr_text, category)
                
                # Organize
                category_path = ensure_category_folder(base_dest, category)
                new_filename = create_organized_filename(file_path, category, description)
                dest_path = os.path.join(category_path, new_filename)
                
                if os.path.exists(dest_path):
                    results.append(f"⚠️  {filename} - Already exists")
                    error_count += 1
                else:
                    shutil.move(file_path, dest_path)
                    results.append(f"✅ {filename} → {category}/{new_filename}")
                    success_count += 1
                    
            except Exception as e:
                results.append(f"❌ {filename} - Error: {str(e)}")
                error_count += 1
        
        result = f"📊 Batch Organization Complete\n\n"
        result += f"✅ Success: {success_count}\n"
        result += f"❌ Errors: {error_count}\n\n"
        result += "Details:\n" + "\n".join(results)
        
        return result
        
    except ValueError:
        return f"❌ Error: Invalid limit value: {limit}"
    except Exception as e:
        logger.error(f"Error in batch organize: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def list_categories(dest_dir: str = "") -> str:
    """List all existing categories in the organized screenshots folder."""
    logger.info("Listing categories")
    
    base_dest = dest_dir.strip() if dest_dir.strip() else DEFAULT_ORGANIZED_DIR
    base_dest = os.path.expanduser(base_dest)
    
    try:
        if not os.path.exists(base_dest):
            return f"📁 No organized folder exists yet at: {base_dest}"
        
        categories = get_user_categories(base_dest)
        
        if not categories:
            return f"📁 No categories found in: {base_dest}"
        
        # Count files in each category
        category_info = []
        for cat in sorted(categories):
            cat_path = os.path.join(base_dest, cat)
            file_count = len([f for f in os.listdir(cat_path) if os.path.isfile(os.path.join(cat_path, f))])
            category_info.append(f"📂 {cat}: {file_count} file(s)")
        
        result = f"🏷️  Categories in {base_dest}:\n\n"
        result += "\n".join(category_info)
        
        return result
        
    except Exception as e:
        logger.error(f"Error listing categories: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def search_screenshots(query: str = "", category: str = "", dest_dir: str = "") -> str:
    """Search organized screenshots by OCR text content or category."""
    logger.info(f"Searching screenshots for: {query}")
    
    if not query.strip():
        return "❌ Error: Search query is required"
    
    base_dest = dest_dir.strip() if dest_dir.strip() else DEFAULT_ORGANIZED_DIR
    base_dest = os.path.expanduser(base_dest)
    
    if not os.path.exists(base_dest):
        return f"❌ Error: Organized folder not found: {base_dest}"
    
    try:
        search_query = query.strip().lower()
        results = []
        
        # Determine which categories to search
        if category.strip():
            categories = [category.strip()]
        else:
            categories = get_user_categories(base_dest)
        
        for cat in categories:
            cat_path = os.path.join(base_dest, cat)
            if not os.path.exists(cat_path):
                continue
            
            for filename in os.listdir(cat_path):
                file_path = os.path.join(cat_path, filename)
                if not os.path.isfile(file_path):
                    continue
                
                # Check filename match
                if search_query in filename.lower():
                    results.append((cat, filename, "filename"))
                    continue
                
                # Perform OCR and check content
                try:
                    ocr_text = perform_ocr(file_path)
                    if search_query in ocr_text.lower():
                        results.append((cat, filename, "content"))
                except:
                    pass
        
        if not results:
            return f"🔍 No screenshots found matching: {query}"
        
        result = f"🔍 Found {len(results)} screenshot(s) matching '{query}':\n\n"
        for cat, filename, match_type in results:
            result += f"📂 {cat}/{filename}\n"
            result += f"   Match: {match_type}\n"
        
        return result
        
    except Exception as e:
        logger.error(f"Error searching screenshots: {e}")
        return f"❌ Error: {str(e)}"


# === SERVER STARTUP ===
if __name__ == "__main__":
    logger.info("Starting Screenshot Organizer MCP server...")
    
    # Check if Tesseract is available
    try:
        pytesseract.get_tesseract_version()
        logger.info("Tesseract OCR is available")
    except:
        logger.warning("Tesseract OCR not found - OCR features may not work")
    
    try:
        mcp.run(transport='stdio')
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)