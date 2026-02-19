#!/usr/bin/env python3
"""
Visualize detections from attention_4gb_v123_augmented_maximum_speed2 model
Shows bounding boxes and confidence scores on the test image
"""

import os
import sys
from pathlib import Path

import cv2
import django
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "avicast_project.settings.development")
django.setup()


def visualize_detections():
    """Visualize detections on the test image"""
    print("[INFO] Creating visualization of detections...")
    print("=" * 60)

    try:
        from apps.image_processing.bird_detection_service import BirdDetectionService

        # Path to the model
        model_path = project_root / "attention_4gb_v123_augmented_maximum_speed2" / "weights" / "best.pt"
        image_path = project_root / "chinese_egret_0098.PNG"
        output_path = project_root / "v123_detection_visualization.jpg"

        if not model_path.exists():
            print(f"[FAIL] Model not found: {model_path}")
            return False

        if not image_path.exists():
            print(f"[FAIL] Image not found: {image_path}")
            return False

        # Load model
        print(f"[INFO] Loading model...")
        service = BirdDetectionService(model_path=str(model_path))

        # Load image
        print(f"[INFO] Loading image: {image_path.name}")
        image = Image.open(image_path)
        image_rgb = image.convert("RGB")
        image_array = np.array(image_rgb)

        # Run detection
        print(f"[INFO] Running detection...")
        with open(image_path, "rb") as f:
            image_content = f.read()

        result = service.detect_birds(image_content, image_path.name)

        if not result["success"]:
            print(f"[FAIL] Detection failed: {result.get('error', 'Unknown error')}")
            return False

        detections = result.get("detections", [])
        print(f"[OK] Found {len(detections)} detections")

        # Create visualization
        draw = ImageDraw.Draw(image_rgb)

        # Try to load a font, fallback to default if not available
        try:
            # Try to use a larger font if available
            font = ImageFont.truetype("arial.ttf", 20)
            font_small = ImageFont.truetype("arial.ttf", 16)
        except:
            try:
                font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
                font_small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
            except:
                font = ImageFont.load_default()
                font_small = ImageFont.load_default()

        # Color palette for different detections
        colors = [
            (255, 0, 0),    # Red
            (0, 255, 0),    # Green
            (0, 0, 255),    # Blue
            (255, 255, 0),  # Yellow
            (255, 0, 255),  # Magenta
            (0, 255, 255),  # Cyan
        ]

        # Draw each detection
        for i, detection in enumerate(detections):
            bbox = detection.get("bounding_box", {})
            species = detection.get("species", "Unknown")
            confidence = detection.get("confidence", 0.0)
            detection_id = detection.get("id", "N/A")

            x = bbox.get("x", 0)
            y = bbox.get("y", 0)
            w = bbox.get("width", 0)
            h = bbox.get("height", 0)

            # Get color for this detection
            color = colors[i % len(colors)]

            # Draw bounding box
            draw.rectangle(
                [(x, y), (x + w, y + h)],
                outline=color,
                width=3
            )

            # Draw label background
            label_text = f"{species} {confidence:.1%}"
            label_bg_height = 40
            label_bg = Image.new("RGBA", (200, label_bg_height), (*color, 200))
            image_rgb.paste(label_bg, (x, max(0, y - label_bg_height)), label_bg)

            # Draw label text
            try:
                draw.text(
                    (x + 5, max(5, y - label_bg_height + 5)),
                    label_text,
                    fill=(255, 255, 255),
                    font=font_small
                )
                draw.text(
                    (x + 5, max(25, y - label_bg_height + 25)),
                    f"ID: {detection_id}",
                    fill=(255, 255, 255),
                    font=font_small
                )
            except:
                # Fallback if font rendering fails
                draw.text(
                    (x + 5, max(5, y - label_bg_height + 5)),
                    label_text,
                    fill=(255, 255, 255)
                )

            print(f"   Detection {i+1}: {species} ({confidence:.1%}) at ({x}, {y}, {w}x{h})")

        # Save visualization
        print(f"\n[INFO] Saving visualization to: {output_path.name}")
        image_rgb.save(output_path, "JPEG", quality=95)
        print(f"[OK] Visualization saved successfully!")
        print(f"   Output file: {output_path}")
        print(f"   File size: {output_path.stat().st_size / (1024**2):.2f} MB")

        # Print summary
        print(f"\n[SUMMARY] Detection Summary:")
        print(f"   Total detections: {len(detections)}")
        confidences = [d.get("confidence", 0.0) for d in detections]
        if confidences:
            print(f"   Average confidence: {sum(confidences) / len(confidences):.2%}")
            print(f"   Confidence range: {min(confidences):.2%} - {max(confidences):.2%}")

        return True

    except Exception as e:
        print(f"[FAIL] Error creating visualization: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("[VISUALIZE] V123 Model Detection Visualization")
    print("=" * 60)
    success = visualize_detections()
    if success:
        print("\n[SUCCESS] Visualization complete!")
    else:
        print("\n[FAIL] Visualization failed!")
    sys.exit(0 if success else 1)






