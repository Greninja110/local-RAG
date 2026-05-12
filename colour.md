# Color Palette Analysis for Portfolio Website

## Light Theme Colors

### Primary Colors
- **Background**: `#f8f9fa` (Main background)
- **Content Background**: `#f0f4f8` (Content area background)
- **Sidebar Background**: `#ffffff` (White sidebar)
- **Card Background**: `#ffffff` (White cards)

### Text Colors
- **Primary Text**: `#333333` (Dark gray)
- **Title/Headings**: `#212529` (Darker gray/black)
- **Secondary Text**: `#6c757d` (Medium gray)

### Accent & Interactive Colors
- **Primary Accent**: `#4361ee` (Blue)
- **Accent Gradient**: `linear-gradient(135deg, #4361ee 0%, #3a0ca3 100%)`
- **Hover Background**: `#e9ecef` (Light gray)

### Border & Shadow Colors
- **Border**: `#dee2e6` (Light gray border)
- **Shadow Small**: `rgba(0, 0, 0, 0.05)`
- **Shadow Medium**: `rgba(0, 0, 0, 0.07)`
- **Shadow Large**: `rgba(0, 0, 0, 0.1)`

### Specific UI Elements
- **Success**: `#28a745` (Green)
- **Error**: `#dc3545` (Red)
- **Info**: `#007bff` (Blue)
- **Warning**: `#6c757d` (Gray)

---

## Dark Theme Colors

### Primary Colors
- **Background**: `#0f172a` (Deep blue-black)
- **Content Background**: `#0f172a` (Same as main background)
- **Sidebar Background**: `#1e293b` (Rich navy)
- **Card Background**: `#1e293b` (Rich navy cards)

### Text Colors
- **Primary Text**: `#e2e8f0` (Light blue-gray)
- **Title/Headings**: `#f8fafc` (Near white)
- **Secondary Text**: `#94a3b8` (Medium blue-gray)

### Accent & Interactive Colors
- **Primary Accent**: `#6366f1` (Indigo)
- **Accent Gradient**: `linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)`
- **Hover Background**: `#334155` (Medium blue-gray)

### Border & Shadow Colors
- **Border**: `#334155` (Medium blue-gray border)
- **Shadow Small**: `rgba(0, 0, 0, 0.2)`
- **Shadow Medium**: `rgba(0, 0, 0, 0.25)`
- **Shadow Large**: `rgba(0, 0, 0, 0.3)`

### Specific UI Elements
- **Success**: `#28a745` (Green - same as light)
- **Error**: `#dc3545` (Red - same as light)
- **Info**: `#007bff` (Blue - same as light)
- **Warning**: `#6c757d` (Gray - same as light)

---

## Additional Color Variations

### Light Theme Variations
- **Background gradients**: `rgba(67, 97, 238, 0.03)` (Very subtle blue tints)
- **Card hover**: `rgba(67, 97, 238, 0.08)` (Light blue background)
- **Active elements**: `rgba(67, 97, 238, 0.1)` to `rgba(67, 97, 238, 0.2)`
- **Focus states**: `rgba(67, 97, 238, 0.2)` (Blue glow)

### Dark Theme Variations
- **Background gradients**: `rgba(99, 102, 241, 0.05)` (Very subtle indigo tints)
- **Card hover**: `rgba(99, 102, 241, 0.1)` to `rgba(99, 102, 241, 0.15)`
- **Active elements**: `rgba(99, 102, 241, 0.08)` to `rgba(99, 102, 241, 0.2)`
- **Focus states**: `rgba(99, 102, 241, 0.2)` (Indigo glow)

### Mobile Theme Toggle Colors
- **Light theme hamburger**: `#e9eaf7` background, `#d8d9e8` border
- **Dark theme hamburger**: `#2c3246` background, `#3a4058` border

---

## CSS Variable Reference

### Light Theme Variables
```css
--light-bg: #f8f9fa
--light-sidebar-bg: #ffffff
--light-content-bg: #f0f4f8
--light-text: #333333
--light-title: #212529
--light-accent: #4361ee
--light-accent-gradient: linear-gradient(135deg, #4361ee 0%, rgb(58, 12, 163) 100%)
--light-secondary: #6c757d
--light-border: #dee2e6
--light-card-bg: #ffffff
--light-hover: #e9ecef
```

### Dark Theme Variables
```css
--dark-bg: #0f172a
--dark-sidebar-bg: #1e293b
--dark-content-bg: #0f172a
--dark-text: #e2e8f0
--dark-title: #f8fafc
--dark-accent: #6366f1
--dark-accent-gradient: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)
--dark-secondary: #94a3b8
--dark-border: #334155
--dark-card-bg: #1e293b
--dark-hover: #334155
```

---

## Design Notes

Your color scheme follows a modern, professional aesthetic with:
- Consistent blue/indigo accent colors across both themes
- Good contrast ratios for accessibility
- Subtle gradients and transparency effects
- Clean, minimal color palette that maintains readability
- Smooth transitions between light and dark themes