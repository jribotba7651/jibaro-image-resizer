import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from PIL import Image, ImageTk, ImageFilter
import threading
import os
from pathlib import Path
import io
import numpy as np

try:
    from rembg import remove, new_session
except ImportError:
    print("rembg not installed. Run: pip install rembg")
    exit(1)

try:
    import cv2
except ImportError:
    print("opencv-python not installed. Run: pip install opencv-python")
    exit(1)


class BackgroundRemover:
    def __init__(self, root):
        self.root = root
        self.root.title("Jibaro Background Remover - Lightweight & High Quality")
        self.root.geometry("1200x800")

        # Initialize session with lightweight model
        self.model_name = "u2net"  # Can switch to u2net_human_seg for smaller size
        self.session = None
        self.init_model()

        # Variables
        self.original_image = None
        self.processed_image = None
        self.preview_image = None
        self.current_file_path = None
        self.processing = False

        # Quality parameters
        self.alpha_matting = tk.BooleanVar(value=True)
        self.alpha_matting_foreground_threshold = tk.IntVar(value=240)
        self.alpha_matting_background_threshold = tk.IntVar(value=10)
        self.alpha_matting_erode_size = tk.IntVar(value=10)
        self.edge_feather = tk.IntVar(value=0)
        self.post_process_blur = tk.IntVar(value=0)

        # Text preservation parameters
        self.preserve_text = tk.BooleanVar(value=False)
        self.text_sensitivity = tk.IntVar(value=30)

        # Manual eraser/brush parameters
        self.eraser_mode = tk.BooleanVar(value=False)
        self.brush_size = tk.IntVar(value=20)
        self.drawing = False
        self.last_x = 0
        self.last_y = 0
        self.edited_image = None  # Image with manual edits
        self.undo_stack = []  # Stack for undo functionality
        self.canvas_image_item = None  # Canvas image reference

        self.setup_ui()

    def init_model(self):
        """Initialize the rembg model session"""
        try:
            self.session = new_session(self.model_name)
            print(f"Model '{self.model_name}' loaded successfully")
        except Exception as e:
            messagebox.showerror("Model Error", f"Failed to load model: {str(e)}")

    def setup_ui(self):
        # Menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Image", command=self.open_image, accelerator="Ctrl+O")
        file_menu.add_command(label="Save Result", command=self.save_image, accelerator="Ctrl+S")
        file_menu.add_separator()
        file_menu.add_command(label="Batch Process", command=self.batch_process)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)

        # Keyboard shortcuts
        self.root.bind('<Control-o>', lambda e: self.open_image())
        self.root.bind('<Control-s>', lambda e: self.save_image())

        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left panel container with scrollbar
        left_panel_container = ttk.LabelFrame(main_frame, text="Controls", padding=0)
        left_panel_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Canvas and scrollbar for controls
        control_canvas = tk.Canvas(left_panel_container, width=280, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_panel_container, orient="vertical", command=control_canvas.yview)

        # Scrollable frame inside canvas
        control_frame = ttk.Frame(control_canvas)
        control_frame.bind(
            "<Configure>",
            lambda e: control_canvas.configure(scrollregion=control_canvas.bbox("all"))
        )

        control_canvas.create_window((0, 0), window=control_frame, anchor="nw")
        control_canvas.configure(yscrollcommand=scrollbar.set)

        # Pack canvas and scrollbar
        control_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Enable mousewheel scrolling
        def _on_mousewheel(event):
            control_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        control_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # Add padding to inner frame
        control_frame.config(padding=10)

        # Buttons
        ttk.Button(control_frame, text="Open Image", command=self.open_image, width=20).pack(pady=5)
        ttk.Button(control_frame, text="Process Image", command=self.process_image, width=20).pack(pady=5)
        ttk.Button(control_frame, text="Save Result", command=self.save_image, width=20).pack(pady=5)

        ttk.Separator(control_frame, orient='horizontal').pack(fill=tk.X, pady=10)

        # Model selection
        ttk.Label(control_frame, text="Model:").pack(anchor=tk.W, pady=(5, 0))
        model_frame = ttk.Frame(control_frame)
        model_frame.pack(fill=tk.X, pady=5)

        self.model_var = tk.StringVar(value=self.model_name)
        models = [
            ("u2net (25MB, Best Quality)", "u2net"),
            ("u2net_human_seg (12MB, Human Only)", "u2net_human_seg"),
            ("u2netp (4MB, Lightweight)", "u2netp"),
        ]

        for text, value in models:
            ttk.Radiobutton(control_frame, text=text, variable=self.model_var,
                          value=value, command=self.change_model).pack(anchor=tk.W, padx=10)

        ttk.Separator(control_frame, orient='horizontal').pack(fill=tk.X, pady=10)

        # Quality settings
        ttk.Label(control_frame, text="Quality Settings:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(5, 10))

        # Alpha matting toggle
        ttk.Checkbutton(control_frame, text="Enable Alpha Matting (Better Edges)",
                       variable=self.alpha_matting, command=self.on_setting_change).pack(anchor=tk.W, pady=2)

        # Foreground threshold
        self.create_slider(control_frame, "Foreground Threshold:",
                          self.alpha_matting_foreground_threshold, 0, 255, self.on_setting_change)

        # Background threshold
        self.create_slider(control_frame, "Background Threshold:",
                          self.alpha_matting_background_threshold, 0, 255, self.on_setting_change)

        # Erode size
        self.create_slider(control_frame, "Alpha Erode Size:",
                          self.alpha_matting_erode_size, 0, 40, self.on_setting_change)

        # Edge feather
        self.create_slider(control_frame, "Edge Feather (px):",
                          self.edge_feather, 0, 50, self.on_setting_change)

        # Post-process blur
        self.create_slider(control_frame, "Edge Smoothing:",
                          self.post_process_blur, 0, 20, self.on_setting_change)

        ttk.Separator(control_frame, orient='horizontal').pack(fill=tk.X, pady=10)

        # Text preservation
        ttk.Label(control_frame, text="Text Preservation:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(5, 5))
        ttk.Checkbutton(control_frame, text="Preserve Text & Details (for text on objects)",
                       variable=self.preserve_text, command=self.on_setting_change).pack(anchor=tk.W, pady=2)

        # Text sensitivity slider
        self.create_slider(control_frame, "Text Detection Sensitivity:",
                          self.text_sensitivity, 10, 100, self.on_setting_change)

        ttk.Separator(control_frame, orient='horizontal').pack(fill=tk.X, pady=10)

        # Manual Eraser/Brush
        ttk.Label(control_frame, text="Manual Eraser:", font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(5, 5))

        # Eraser mode toggle
        self.eraser_checkbox = ttk.Checkbutton(
            control_frame,
            text="Enable Eraser Mode (click & drag to remove)",
            variable=self.eraser_mode,
            command=self.toggle_eraser_mode
        )
        self.eraser_checkbox.pack(anchor=tk.W, pady=2)

        # Brush size slider
        self.create_slider(control_frame, "Brush Size (px):",
                          self.brush_size, 5, 100, lambda: None)

        # Eraser control buttons
        eraser_btn_frame = ttk.Frame(control_frame)
        eraser_btn_frame.pack(fill=tk.X, pady=5)

        ttk.Button(eraser_btn_frame, text="Undo", command=self.undo_eraser, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(eraser_btn_frame, text="Reset", command=self.reset_eraser, width=10).pack(side=tk.LEFT, padx=2)

        ttk.Separator(control_frame, orient='horizontal').pack(fill=tk.X, pady=10)

        # Info label
        self.info_label = ttk.Label(control_frame, text="No image loaded", wraplength=200)
        self.info_label.pack(anchor=tk.W, pady=5)

        # Progress bar
        self.progress = ttk.Progressbar(control_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=10)

        # Right panel - Image preview
        preview_frame = ttk.Frame(main_frame)
        preview_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Canvas for image display
        self.canvas = tk.Canvas(preview_frame, bg='#2b2b2b', cursor='arrow')
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Bind mouse events for eraser mode
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<B1-Motion>', self.on_canvas_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_canvas_release)
        self.canvas.bind('<Motion>', self.on_canvas_motion)

        # Status bar
        self.status_bar = ttk.Label(self.root, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def create_slider(self, parent, label, variable, from_, to, command):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=5)

        ttk.Label(frame, text=label).pack(anchor=tk.W)

        slider_frame = ttk.Frame(frame)
        slider_frame.pack(fill=tk.X)

        slider = ttk.Scale(slider_frame, from_=from_, to=to, variable=variable,
                          orient=tk.HORIZONTAL, command=lambda v: command())
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

        value_label = ttk.Label(slider_frame, text=str(variable.get()), width=5)
        value_label.pack(side=tk.LEFT, padx=5)

        # Update label when slider changes
        variable.trace_add('write', lambda *args: value_label.config(text=str(variable.get())))

    def change_model(self):
        """Change the background removal model"""
        new_model = self.model_var.get()
        if new_model != self.model_name:
            self.status_bar.config(text=f"Loading model: {new_model}...")
            self.root.update()
            self.model_name = new_model
            self.init_model()
            self.status_bar.config(text=f"Model changed to: {new_model}")

            # Reprocess if image is loaded
            if self.original_image:
                self.process_image()

    def open_image(self):
        file_path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp"),
                ("All files", "*.*")
            ]
        )

        if file_path:
            try:
                self.current_file_path = file_path
                self.original_image = Image.open(file_path)

                # Convert RGBA to RGB if needed for processing
                if self.original_image.mode == 'RGBA':
                    # Keep original for display
                    pass
                elif self.original_image.mode != 'RGB':
                    self.original_image = self.original_image.convert('RGB')

                # Update info
                width, height = self.original_image.size
                file_size = os.path.getsize(file_path) / (1024 * 1024)  # MB
                self.info_label.config(
                    text=f"Image loaded:\n{width}x{height}px\n{file_size:.2f}MB"
                )

                # Display original
                self.display_image(self.original_image)
                self.status_bar.config(text=f"Loaded: {os.path.basename(file_path)}")

            except Exception as e:
                messagebox.showerror("Error", f"Failed to open image: {str(e)}")

    def process_image(self):
        if not self.original_image:
            messagebox.showwarning("No Image", "Please open an image first")
            return

        if self.processing:
            return

        self.processing = True
        self.progress.start()
        self.status_bar.config(text="Processing image...")

        # Process in background thread
        thread = threading.Thread(target=self._process_image_thread)
        thread.daemon = True
        thread.start()

    def _process_image_thread(self):
        try:
            # Prepare input
            input_image = self.original_image

            # Remove background with quality settings
            output = remove(
                input_image,
                session=self.session,
                alpha_matting=self.alpha_matting.get(),
                alpha_matting_foreground_threshold=self.alpha_matting_foreground_threshold.get(),
                alpha_matting_background_threshold=self.alpha_matting_background_threshold.get(),
                alpha_matting_erode_size=self.alpha_matting_erode_size.get(),
            )

            # Convert to PIL Image if needed
            if isinstance(output, bytes):
                output = Image.open(io.BytesIO(output))

            # Text preservation processing
            if self.preserve_text.get():
                output = self.preserve_text_details(input_image, output, self.text_sensitivity.get())

            # Post-processing
            if self.edge_feather.get() > 0:
                output = self.apply_edge_feather(output, self.edge_feather.get())

            if self.post_process_blur.get() > 0:
                output = self.apply_edge_smoothing(output, self.post_process_blur.get())

            self.processed_image = output

            # Update UI in main thread
            self.root.after(0, self._process_complete)

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Processing Error", str(e)))
            self.root.after(0, self._process_complete)

    def _process_complete(self):
        self.processing = False
        self.progress.stop()

        if self.processed_image:
            self.display_image(self.processed_image)
            self.status_bar.config(text="Processing complete!")
        else:
            self.status_bar.config(text="Processing failed")

    def apply_edge_feather(self, image, radius):
        """Apply edge feathering for smoother transitions"""
        if image.mode != 'RGBA':
            return image

        # Extract alpha channel
        r, g, b, a = image.split()

        # Apply gaussian blur to alpha
        a = a.filter(ImageFilter.GaussianBlur(radius=radius))

        # Recombine
        return Image.merge('RGBA', (r, g, b, a))

    def apply_edge_smoothing(self, image, amount):
        """Apply edge smoothing using bilateral-like filter"""
        if image.mode != 'RGBA':
            return image

        r, g, b, a = image.split()

        # Smooth the alpha channel edges
        a = a.filter(ImageFilter.SMOOTH_MORE) if amount > 10 else a.filter(ImageFilter.SMOOTH)

        return Image.merge('RGBA', (r, g, b, a))

    def preserve_text_details(self, original_image, processed_image, sensitivity):
        """
        Detect and preserve text and high-contrast details in the image
        by combining edge detection with the AI-generated mask.

        Args:
            original_image: Original input image (PIL Image)
            processed_image: AI-processed image with background removed (PIL Image with alpha)
            sensitivity: Detection sensitivity (10-100, higher = more sensitive)

        Returns:
            PIL Image with text/details preserved
        """
        try:
            # Convert PIL images to numpy arrays for OpenCV processing
            orig_array = np.array(original_image.convert('RGB'))

            # Convert to grayscale for edge detection
            gray = cv2.cvtColor(orig_array, cv2.COLOR_RGB2GRAY)

            # Apply bilateral filter to reduce noise while preserving edges
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)

            # Adaptive thresholding to detect text and high-contrast areas
            # This works well for text on varying backgrounds
            adaptive_thresh = cv2.adaptiveThreshold(
                denoised, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV,
                blockSize=11,
                C=2
            )

            # Edge detection using Canny
            # Adjust thresholds based on sensitivity (higher sensitivity = lower thresholds)
            lower_threshold = max(20, 100 - sensitivity)
            upper_threshold = max(60, 200 - sensitivity)
            edges = cv2.Canny(denoised, lower_threshold, upper_threshold)

            # Combine adaptive threshold and edges
            text_mask = cv2.bitwise_or(adaptive_thresh, edges)

            # Morphological operations to connect text regions and remove noise
            # Use sensitivity to adjust kernel size
            kernel_size = max(2, int(5 - sensitivity / 25))
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))

            # Close small gaps in text
            text_mask = cv2.morphologyEx(text_mask, cv2.MORPH_CLOSE, kernel, iterations=2)

            # Remove very small noise
            text_mask = cv2.morphologyEx(text_mask, cv2.MORPH_OPEN, kernel, iterations=1)

            # Dilate to ensure we capture full text
            dilate_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            text_mask = cv2.dilate(text_mask, dilate_kernel, iterations=1)

            # Get the alpha channel from processed image
            if processed_image.mode == 'RGBA':
                r, g, b, ai_alpha = processed_image.split()
                ai_alpha_array = np.array(ai_alpha)
            else:
                # If no alpha, create full mask
                ai_alpha_array = np.full(gray.shape, 255, dtype=np.uint8)

            # Combine AI mask with text mask
            # Where text is detected, set alpha to 255 (fully opaque)
            # Where AI detected foreground, keep AI's alpha
            # Use maximum of both masks to preserve both AI detection and text
            combined_alpha = np.maximum(ai_alpha_array, text_mask)

            # Optional: Smooth the transitions slightly to avoid harsh edges
            combined_alpha = cv2.GaussianBlur(combined_alpha, (3, 3), 0)

            # Convert back to PIL Image
            combined_alpha_pil = Image.fromarray(combined_alpha, mode='L')

            # Merge with original RGB channels
            if processed_image.mode == 'RGBA':
                r, g, b, _ = processed_image.split()
            else:
                processed_rgb = processed_image.convert('RGB')
                r, g, b = processed_rgb.split()

            result = Image.merge('RGBA', (r, g, b, combined_alpha_pil))

            return result

        except Exception as e:
            print(f"Error in text preservation: {e}")
            # Return original processed image if text detection fails
            return processed_image

    def toggle_eraser_mode(self):
        """Toggle eraser mode on/off"""
        if self.eraser_mode.get():
            if not self.processed_image:
                messagebox.showwarning("No Image", "Please process an image first before using eraser")
                self.eraser_mode.set(False)
                return

            # Initialize edited image from processed image
            self.edited_image = self.processed_image.copy()
            self.undo_stack = []
            self.canvas.config(cursor='crosshair')
            self.status_bar.config(text="Eraser Mode: Click and drag to remove areas")
        else:
            self.canvas.config(cursor='arrow')
            self.status_bar.config(text="Eraser Mode: Disabled")

    def on_canvas_click(self, event):
        """Handle mouse click on canvas"""
        if self.eraser_mode.get() and self.edited_image:
            self.drawing = True
            self.last_x = event.x
            self.last_y = event.y

            # Save current state for undo
            self.undo_stack.append(self.edited_image.copy())
            if len(self.undo_stack) > 10:  # Limit undo stack to 10
                self.undo_stack.pop(0)

    def on_canvas_drag(self, event):
        """Handle mouse drag on canvas"""
        if self.eraser_mode.get() and self.drawing and self.edited_image:
            # Apply eraser stroke
            self.apply_eraser_stroke(self.last_x, self.last_y, event.x, event.y)

            # Update display
            self.display_image(self.edited_image)

            self.last_x = event.x
            self.last_y = event.y

    def on_canvas_release(self, event):
        """Handle mouse release on canvas"""
        if self.eraser_mode.get():
            self.drawing = False

    def on_canvas_motion(self, event):
        """Handle mouse motion on canvas (for cursor preview)"""
        if self.eraser_mode.get() and self.edited_image:
            # Optional: Could draw a circle preview of brush size here
            pass

    def apply_eraser_stroke(self, x1, y1, x2, y2):
        """Apply eraser stroke from (x1, y1) to (x2, y2) on canvas coordinates"""
        if not self.edited_image:
            return

        # Get image dimensions and canvas dimensions
        img_width, img_height = self.edited_image.size
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        # Calculate scale and offset (same as display_image)
        scale = min(canvas_width / img_width, canvas_height / img_height, 1.0)
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        offset_x = (canvas_width - new_width) // 2
        offset_y = (canvas_height - new_height) // 2

        # Convert canvas coordinates to image coordinates
        img_x1 = int((x1 - offset_x) / scale)
        img_y1 = int((y1 - offset_y) / scale)
        img_x2 = int((x2 - offset_x) / scale)
        img_y2 = int((y2 - offset_y) / scale)

        # Clamp to image bounds
        img_x1 = max(0, min(img_width - 1, img_x1))
        img_y1 = max(0, min(img_height - 1, img_y1))
        img_x2 = max(0, min(img_width - 1, img_x2))
        img_y2 = max(0, min(img_height - 1, img_y2))

        # Convert to numpy array
        img_array = np.array(self.edited_image)

        if img_array.shape[2] != 4:
            # Convert to RGBA if not already
            self.edited_image = self.edited_image.convert('RGBA')
            img_array = np.array(self.edited_image)

        # Get brush size in image coordinates
        brush_size_img = int(self.brush_size.get() / scale)
        brush_size_img = max(1, brush_size_img)  # At least 1 pixel

        # Draw line with brush
        # Calculate number of steps for smooth line
        distance = max(abs(img_x2 - img_x1), abs(img_y2 - img_y1))
        steps = max(1, distance)

        for i in range(steps + 1):
            t = i / max(1, steps)
            x = int(img_x1 + t * (img_x2 - img_x1))
            y = int(img_y1 + t * (img_y2 - img_y1))

            # Create circular brush
            for dx in range(-brush_size_img, brush_size_img + 1):
                for dy in range(-brush_size_img, brush_size_img + 1):
                    if dx*dx + dy*dy <= brush_size_img * brush_size_img:
                        px = x + dx
                        py = y + dy
                        if 0 <= px < img_width and 0 <= py < img_height:
                            # Set alpha to 0 (transparent)
                            img_array[py, px, 3] = 0

        # Convert back to PIL Image
        self.edited_image = Image.fromarray(img_array, 'RGBA')

    def undo_eraser(self):
        """Undo last eraser stroke"""
        if not self.eraser_mode.get():
            messagebox.showwarning("Eraser Mode", "Enable eraser mode first")
            return

        if self.undo_stack:
            self.edited_image = self.undo_stack.pop()
            self.display_image(self.edited_image)
            self.status_bar.config(text="Undo: Last stroke removed")
        else:
            messagebox.showinfo("Undo", "No more actions to undo")

    def reset_eraser(self):
        """Reset to original processed image"""
        if not self.processed_image:
            messagebox.showwarning("No Image", "Please process an image first")
            return

        if messagebox.askyesno("Reset Eraser", "Reset all manual edits and return to AI result?"):
            self.edited_image = self.processed_image.copy()
            self.undo_stack = []
            self.display_image(self.edited_image)
            self.status_bar.config(text="Reset: All manual edits removed")

    def on_setting_change(self):
        """Auto-reprocess when settings change (with debouncing)"""
        if self.processed_image and not self.processing:
            # Cancel existing timer if any
            if hasattr(self, '_setting_timer'):
                self.root.after_cancel(self._setting_timer)

            # Set new timer (500ms debounce)
            self._setting_timer = self.root.after(500, self.process_image)

    def display_image(self, image):
        """Display image on canvas with proper scaling"""
        if not image:
            return

        # Get canvas size
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width < 100:  # Canvas not yet rendered
            canvas_width = 800
            canvas_height = 600

        # Calculate scaling
        img_width, img_height = image.size
        scale = min(canvas_width / img_width, canvas_height / img_height, 1.0)

        new_width = int(img_width * scale)
        new_height = int(img_height * scale)

        # Resize for display (keep original for processing)
        display_img = image.copy()
        display_img.thumbnail((new_width, new_height), Image.Resampling.LANCZOS)

        # Create checkerboard background for transparency
        if display_img.mode == 'RGBA':
            background = self.create_checkerboard(new_width, new_height)
            background.paste(display_img, (0, 0), display_img)
            display_img = background

        # Convert to PhotoImage
        self.preview_image = ImageTk.PhotoImage(display_img)

        # Display on canvas
        self.canvas.delete("all")
        x = (canvas_width - new_width) // 2
        y = (canvas_height - new_height) // 2
        self.canvas.create_image(x, y, anchor=tk.NW, image=self.preview_image)

    def create_checkerboard(self, width, height, square_size=20):
        """Create checkerboard pattern for transparency visualization"""
        img = Image.new('RGB', (width, height), 'white')
        pixels = img.load()

        for i in range(width):
            for j in range(height):
                if (i // square_size + j // square_size) % 2 == 0:
                    pixels[i, j] = (200, 200, 200)
                else:
                    pixels[i, j] = (255, 255, 255)

        return img

    def save_image(self):
        if not self.processed_image:
            messagebox.showwarning("No Result", "Please process an image first")
            return

        # Use edited image if available, otherwise use processed image
        image_to_save = self.edited_image if self.edited_image else self.processed_image

        # Suggest filename
        if self.current_file_path:
            base_name = Path(self.current_file_path).stem
            default_name = f"{base_name}_no_bg.png"
        else:
            default_name = "output_no_bg.png"

        file_path = filedialog.asksaveasfilename(
            title="Save Image",
            defaultextension=".png",
            initialfile=default_name,
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("WebP files", "*.webp"),
                ("All files", "*.*")
            ]
        )

        if file_path:
            try:
                # Save with maximum quality
                if file_path.lower().endswith('.jpg') or file_path.lower().endswith('.jpeg'):
                    # Convert RGBA to RGB for JPEG
                    rgb_image = Image.new('RGB', image_to_save.size, 'white')
                    if image_to_save.mode == 'RGBA':
                        rgb_image.paste(image_to_save, mask=image_to_save.split()[3])
                    else:
                        rgb_image = image_to_save
                    rgb_image.save(file_path, 'JPEG', quality=95, optimize=True)
                elif file_path.lower().endswith('.webp'):
                    image_to_save.save(file_path, 'WEBP', quality=95, lossless=False)
                else:
                    # PNG - lossless
                    image_to_save.save(file_path, 'PNG', optimize=True)

                self.status_bar.config(text=f"Saved: {os.path.basename(file_path)}")
                messagebox.showinfo("Success", f"Image saved successfully:\n{file_path}")

            except Exception as e:
                messagebox.showerror("Save Error", f"Failed to save image: {str(e)}")

    def batch_process(self):
        """Batch process multiple images"""
        file_paths = filedialog.askopenfilenames(
            title="Select Images for Batch Processing",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp"),
                ("All files", "*.*")
            ]
        )

        if not file_paths:
            return

        output_dir = filedialog.askdirectory(title="Select Output Directory")
        if not output_dir:
            return

        # Process in background
        self.status_bar.config(text=f"Batch processing {len(file_paths)} images...")
        self.progress.start()

        def batch_thread():
            success_count = 0
            for i, file_path in enumerate(file_paths):
                try:
                    img = Image.open(file_path)

                    # Remove background
                    output = remove(
                        img,
                        session=self.session,
                        alpha_matting=self.alpha_matting.get(),
                        alpha_matting_foreground_threshold=self.alpha_matting_foreground_threshold.get(),
                        alpha_matting_background_threshold=self.alpha_matting_background_threshold.get(),
                        alpha_matting_erode_size=self.alpha_matting_erode_size.get(),
                    )

                    if isinstance(output, bytes):
                        output = Image.open(io.BytesIO(output))

                    # Text preservation processing
                    if self.preserve_text.get():
                        output = self.preserve_text_details(img, output, self.text_sensitivity.get())

                    # Post-processing
                    if self.edge_feather.get() > 0:
                        output = self.apply_edge_feather(output, self.edge_feather.get())

                    if self.post_process_blur.get() > 0:
                        output = self.apply_edge_smoothing(output, self.post_process_blur.get())

                    # Save
                    base_name = Path(file_path).stem
                    output_path = os.path.join(output_dir, f"{base_name}_no_bg.png")
                    output.save(output_path, 'PNG', optimize=True)

                    success_count += 1
                    self.root.after(0, lambda i=i: self.status_bar.config(
                        text=f"Processing {i+1}/{len(file_paths)}..."
                    ))

                except Exception as e:
                    print(f"Error processing {file_path}: {e}")

            self.root.after(0, lambda: self.progress.stop())
            self.root.after(0, lambda: self.status_bar.config(
                text=f"Batch complete: {success_count}/{len(file_paths)} processed"
            ))
            self.root.after(0, lambda: messagebox.showinfo(
                "Batch Complete",
                f"Successfully processed {success_count}/{len(file_paths)} images"
            ))

        thread = threading.Thread(target=batch_thread)
        thread.daemon = True
        thread.start()


def main():
    root = tk.Tk()
    app = BackgroundRemover(root)
    root.mainloop()


if __name__ == "__main__":
    main()
