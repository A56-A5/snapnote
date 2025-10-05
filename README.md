# SnapNote 📸

Ever wanted to quickly edit screenshots as you take them? **SnapNote** makes it happen! 

A powerful, lightweight screenshot and annotation tool for Windows built with PyQt5. Perfect for quick screenshots, image editing, and visual communication.

![SnapNote Demo](https://img.shields.io/badge/Platform-Windows%2010+-blue) ![Python](https://img.shields.io/badge/Python-3.9+-green) ![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-orange)

## ✨ Features

### 🖼️ Screenshot Capture
- **Global hotkey**: Press `Alt+Shift+S` from anywhere to start capturing
- **Region selection**: Drag to select any area of your screen
- **Instant editing**: Automatically opens the fullscreen editor

### 🎨 Advanced Editor
- **Fullscreen workspace**: Maximum editing area with centered, non-movable canvas
- **Professional tools**:
  - ✏️ **Freehand drawing** with customizable pen color and width
  - 📝 **Text annotations** with font and color customization
  - 🖼️ **Image layers** via drag & drop or file browser
  - ✂️ **Crop tool** with rubber-band selection
  - 🔄 **Transform tool** with resize handles for selected items

### 🎯 Smart Layer System
- **Intelligent Z-ordering**: Text and drawings appear on top of images
- **Layer management**: Bring to front / Send to back controls
- **Non-destructive editing**: Canvas remains fixed while overlays are editable

### 💾 Export Options
- **Copy to clipboard**: `Ctrl+C` for instant sharing
- **Save to file**: `Ctrl+S` with PNG/JPEG support
- **Canvas-only export**: Only captures the canvas area, not the entire scene

### ⌨️ Keyboard Shortcuts
- `Alt+Shift+S` - Start screenshot capture
- `Ctrl+C` - Copy to clipboard
- `Ctrl+S` - Save to file
- `Ctrl+V` - Paste from clipboard
- `Ctrl+Shift+Z` - Undo
- `Ctrl+Y` - Redo
- `Escape` - Cancel current tool

## 🚀 Quick Start

### Prerequisites
- Windows 10 or later
- Python 3.9 or later

### Installation
```bash
# Clone the repository
git clone https://github.com/yourusername/snapnote.git
cd snapnote

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running SnapNote
```bash
python -m snapnote
```

The app will start in the background. Press `Alt+Shift+S` to take your first screenshot!

## 📖 Usage Guide

### Taking Screenshots
1. **Press `Alt+Shift+S`** from anywhere on your system
2. **Drag to select** the area you want to capture
3. **Release mouse** to open the editor

### Editing Images
1. **Add annotations**: Use the Draw tool for freehand drawing
2. **Insert text**: Click the Text tool and click where you want text
3. **Add images**: Use Insert Image or drag & drop files
4. **Transform items**: Select an item and click "Transform Selected" to resize

### Professional Workflow
1. **Take multiple screenshots** - each opens in the same editor as a new layer
2. **Organize layers** - use Bring to Front/Send to Back for proper stacking
3. **Transform elements** - resize images and text to fit your composition
4. **Export results** - copy to clipboard for instant sharing or save for later

## 🛠️ Advanced Features

### Transform Tool
- **Select any image or text** and click "Transform Selected"
- **Drag the 8 handles** around the item to resize it
- **Real-time preview** shows changes as you drag
- **Precise control** - small movements = small changes

### Layer Management
- **Smart ordering**: Text and drawings always appear on top of images
- **Canvas protection**: The base canvas cannot be moved or selected
- **Visual feedback**: Canvas outline shows the export boundaries

### Undo/Redo System
- **Full history**: Every action is saved and can be undone
- **Scene snapshots**: Complete state preservation for reliable undo/redo
- **Keyboard shortcuts**: Quick access to undo/redo operations

## 🔧 Troubleshooting

### Global Hotkey Not Working
If `Alt+Shift+S` doesn't work:
1. **Run as Administrator**: Right-click Command Prompt → "Run as administrator"
2. **Check permissions**: Some antivirus software may block global hotkeys
3. **Restart the app**: Close and reopen SnapNote

### Performance Issues
- **Close other apps**: Free up system resources for better performance
- **Reduce image sizes**: Large images may slow down the editor
- **Use undo sparingly**: Very long undo chains can use more memory

### Export Problems
- **Check file permissions**: Ensure you have write access to the save location
- **Try different formats**: PNG for transparency, JPEG for smaller files
- **Copy to clipboard**: Use `Ctrl+C` if file saving fails

## 📁 Project Structure

```
snapnote/
├── __init__.py          # Package initialization
├── __main__.py          # Entry point for python -m snapnote
├── app.py              # Main application and hotkey handling
├── editor.py           # Fullscreen editor with all tools
├── overlay.py          # Screenshot selection overlay
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature-name`
3. **Make your changes** and test thoroughly
4. **Commit your changes**: `git commit -m 'Add some feature'`
5. **Push to the branch**: `git push origin feature-name`
6. **Submit a pull request**

### Development Setup
```bash
# Install development dependencies
pip install -r requirements.txt

# Run in development mode
python -m snapnote
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [PyQt5](https://www.riverbankcomputing.com/software/pyqt/)
- Icons from [Icons8](https://icons8.com/)
- Inspired by modern screenshot tools like Snagit and Lightshot

## 📞 Support

- **Issues**: Report bugs and request features on [GitHub Issues](https://github.com/yourusername/snapnote/issues)
- **Discussions**: Join the conversation on [GitHub Discussions](https://github.com/yourusername/snapnote/discussions)

---

**Made with ❤️ for Windows users who need fast, powerful screenshot editing**

