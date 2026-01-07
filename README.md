# Jibaro Background Remover

Lightweight, high-quality background removal tool with advanced tweaking capabilities.

## Features

- **Lightweight**: 40-60MB total size (depending on model)
- **High Quality**: Processes images up to 16K resolution
- **AI-Powered**: Uses U2-Net models for accurate segmentation
- **Text Preservation**: Automatically preserve text and logos on objects
- **Manual Eraser**: NEW v1.2! Click & drag to manually remove unwanted objects
- **Real-time Tweaking**: Adjust quality parameters with live preview
- **Batch Processing**: Process multiple images at once
- **Multiple Models**: Choose between quality and size
- **Edge Refinement**: Professional edge feathering and smoothing
- **Undo/Reset**: Fix mistakes with undo (10 levels) or reset to AI result

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Quick Start

1. **Install Dependencies**
```bash
cd C:\Users\juanr\Desktop\jibaro-image-resizer
pip install -r requirements.txt
```

2. **Run the Application**
```bash
python bg_remover.py
```

On first run, the selected model will be downloaded automatically (one-time download).

## Model Comparison

| Model | Size | Speed | Quality | Best For |
|-------|------|-------|---------|----------|
| **u2net** | 25MB | Medium | Excellent | General use, best quality |
| **u2net_human_seg** | 12MB | Fast | Very Good | People/portraits only |
| **u2netp** | 4MB | Very Fast | Good | Simple backgrounds, speed priority |

## Usage Guide

### Basic Workflow

1. **Open Image**: Click "Open Image" or press `Ctrl+O`
2. **Process**: Click "Process Image" to remove background
3. **Tweak**: Adjust quality settings (auto-reprocesses)
4. **Save**: Click "Save Result" or press `Ctrl+S`

### Quality Settings Explained

#### Alpha Matting
- **Enable**: Better edge detection for hair, fur, and fine details
- **Foreground Threshold** (0-255): Higher = more aggressive foreground detection
  - Default: 240
  - Increase if subject edges are being cut off
  - Decrease if too much background remains

- **Background Threshold** (0-255): Lower = more aggressive background removal
  - Default: 10
  - Increase if subject is being removed
  - Decrease if background remains

- **Alpha Erode Size** (0-40): Edge boundary adjustment
  - Default: 10
  - Increase to shrink foreground edges (remove halos)
  - Decrease to expand foreground edges

#### Edge Effects

- **Edge Feather** (0-50px): Softens edges for natural blending
  - 0 = Sharp edges
  - 10-20 = Natural transition
  - 30+ = Very soft, dreamy effect

- **Edge Smoothing** (0-20): Reduces jagged edges
  - 0 = Original edges
  - 5-10 = Subtle smoothing
  - 15+ = Heavy smoothing

#### Text Preservation (NEW!)

- **Preserve Text & Details**: Enable to keep text, logos, and graphics on objects
  - Use for: T-shirts with prints, products with labels, signs
  - Uses edge detection to identify high-contrast text areas
  - Combines with AI mask to preserve both subject and text

- **Text Detection Sensitivity** (10-100): Adjusts how aggressively text is detected
  - 10-30 = Only bold, high-contrast text
  - 30-50 = Balanced (recommended for most cases)
  - 50-100 = Detects thin text and subtle details

**Common Use Cases:**
- T-shirts with printed text: Sensitivity 35-45
- Product labels: Sensitivity 30-40
- Signs/posters: Sensitivity 40-60
- Handwritten text: Sensitivity 60-80

**Note**: See `TEXT_PRESERVATION_GUIDE.txt` for detailed instructions.

#### Manual Eraser Tool (NEW v1.2!)

The Manual Eraser lets you click and drag to manually remove objects the AI missed.

- **Enable Eraser Mode**: Check the box to activate
- **Brush Size** (5-100px): Adjust size of eraser brush
  - 5-10px = Precision work (small logos, text)
  - 20-30px = General use (medium objects)
  - 50-100px = Large areas (big objects)

**How to Use:**
1. Process your image with AI first
2. Check "Enable Eraser Mode"
3. Adjust brush size as needed
4. Click and drag over areas to remove
5. Click "Undo" to remove last stroke (up to 10 undos)
6. Click "Reset" to return to AI result
7. Save your edited result

**Common Use Cases:**
- Remove logos or watermarks the AI didn't catch
- Clean up background fragments
- Remove text that wasn't preserved
- Refine edges and remove artifacts

**Note**: See `ERASER_GUIDE.txt` for complete instructions and tips.

### Batch Processing

1. Click "File" → "Batch Process"
2. Select multiple images
3. Choose output directory
4. Wait for processing to complete

All images will use current quality settings.

## Tips for Best Results

### For Portraits/People
- Use **u2net_human_seg** model (smaller, optimized)
- Enable Alpha Matting
- Edge Feather: 5-15px for natural hair
- Edge Smoothing: 5-10 for skin

### For Products
- Use **u2net** model (highest quality)
- Disable Alpha Matting for hard edges
- Edge Feather: 0-5px for crisp edges
- Foreground Threshold: 250+

### For Products with Text/Labels (NEW!)
- Use **u2net** model
- Enable **Preserve Text & Details**
- Text Sensitivity: 30-40
- Enable Alpha Matting for smooth edges
- Edge Feather: 2-4px

### For Complex Scenes
- Use **u2net** model
- Enable Alpha Matting
- Adjust thresholds incrementally
- Edge Feather: 10-20px

### For Large Images (8K+)
- The tool automatically handles large images efficiently
- Processing may take 10-30 seconds depending on size
- Full resolution is maintained
- No quality loss from downscaling

## Keyboard Shortcuts

- `Ctrl+O`: Open image
- `Ctrl+S`: Save result

## Supported Formats

### Input
- PNG, JPEG, JPG, BMP, GIF, TIFF, WebP

### Output
- **PNG**: Lossless with transparency (recommended)
- **JPEG**: For opaque backgrounds (smaller file size)
- **WebP**: Modern format with transparency

## Troubleshooting

### "rembg not installed" Error
```bash
pip install rembg
```

### Model Download Fails
- Check internet connection
- The model downloads automatically on first use
- Models are cached at: `~/.u2net/`

### Out of Memory (Large Images)
- Close other applications
- The tool uses tile-based processing for efficiency
- For 16K+ images, allow 30-60 seconds processing time

### Slow Processing
- Switch to **u2netp** model (4MB, faster)
- Disable Alpha Matting
- Close batch operations

## Advanced Configuration

### Change Model Cache Location
Set environment variable before running:
```bash
set U2NET_HOME=D:\my_models
python bg_remover.py
```

### GPU Acceleration (Optional)
For NVIDIA GPUs, install GPU-accelerated runtime:
```bash
pip uninstall onnxruntime
pip install onnxruntime-gpu
```

Requires CUDA 11.x or higher.

## File Size Optimization

### Output File Sizes
- **PNG (Lossless)**: Largest, no quality loss
- **WebP (Quality 95)**: ~40% smaller than PNG
- **JPEG (Quality 95)**: Smallest, no transparency

### Recommendations
- Portraits: WebP or PNG
- Products: PNG for transparency, JPEG for web
- Batch web uploads: WebP or JPEG

## Technical Details

- **Framework**: Python 3.8+
- **GUI**: Tkinter (built-in, no extra dependencies)
- **AI Engine**: ONNX Runtime (efficient, cross-platform)
- **Image Processing**: Pillow (PIL)
- **Threading**: Background processing prevents UI freezing

## Performance

| Image Size | Processing Time | Memory Usage |
|------------|-----------------|--------------|
| 1920×1080 | 1-3 seconds | ~500MB |
| 3840×2160 (4K) | 3-8 seconds | ~1GB |
| 7680×4320 (8K) | 10-25 seconds | ~2GB |

*Times measured on i7 CPU, may vary*

## License

MIT License - Free for personal and commercial use

## Credits

- **U2-Net Model**: [U^2-Net: Going Deeper with Nested U-Structure](https://github.com/xuebinqin/U-2-Net)
- **rembg**: [Background Removal Library](https://github.com/danielgatis/rembg)

## Support

For issues or questions:
1. Check this README
2. Verify installation: `pip list | findstr rembg`
3. Test with different models
4. Adjust quality settings incrementally

---

**Version**: 1.0.0
**Last Updated**: January 2026
**Author**: Jibaro Development Team
