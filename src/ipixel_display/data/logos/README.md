# Logo Transitions Directory

This directory contains BMP image files used for transitions between display modes in Auto Mode.

## Logo Requirements

- **Format**: BMP (Bitmap) files only
- **Recommended Size**: 64x20 pixels (matches display dimensions)
- **File Naming**: Any `.bmp` filename (logos load alphabetically)
- **Color**: Full RGB color supported

## How It Works

- Auto Mode automatically loads all `.bmp` files from this directory
- Logos are rotated in sequence between each display mode
- Logos scroll from right to left across the display
- If no logos are found, transitions are skipped gracefully

## Adding Logos

1. Create or convert your image to BMP format at 64x20 pixels
2. Place the `.bmp` file in this directory
3. Restart Auto Mode to load the new logo

## Example Creation (ImageMagick)

```bash
# Convert and resize any image to BMP
convert input.png -resize 64x20! output.bmp

# Create a simple colored logo
convert -size 64x20 xc:blue logo.bmp
```

## Tips

- Use high contrast colors for better visibility on LED displays
- Keep designs simple - small pixel count limits detail
- Test your logo on the display before relying on it
