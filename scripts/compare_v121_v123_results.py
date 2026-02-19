#!/usr/bin/env python3
"""
Compare processing results between v121 and v123 models
View results outside the system for comparison analysis
"""

import os
import sys
from pathlib import Path

import django

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "avicast_project.settings.development")
django.setup()

from apps.image_processing.models import ProcessingResult, ImageUpload
from django.db.models import Q


def compare_model_results():
    """Compare v121 and v123 processing results"""
    print("=" * 80)
    print("V121 vs V123 Model Comparison")
    print("=" * 80)
    print()

    # Find images with v121 or v123 in title
    v121_images = ImageUpload.objects.filter(title__icontains="v121")
    v123_images = ImageUpload.objects.filter(title__icontains="v123")

    print(f"Found {v121_images.count()} images with 'v121' in title")
    print(f"Found {v123_images.count()} images with 'v123' in title")
    print()

    # Get processing results for v121 images
    v121_results = ProcessingResult.objects.filter(
        image_upload__in=v121_images
    ).select_related('image_upload').order_by('image_upload__title', '-created_at')

    # Get processing results for v123 images
    v123_results = ProcessingResult.objects.filter(
        image_upload__in=v123_images
    ).select_related('image_upload').order_by('image_upload__title', '-created_at')

    print("=" * 80)
    print("V121 MODEL RESULTS")
    print("=" * 80)
    print()

    if v121_results.exists():
        for result in v121_results:
            print(f"Image Title: {result.image_upload.title}")
            print(f"  Model Used: {result.ai_model_used}")
            print(f"  Detected Species: {result.detected_species}")
            print(f"  Total Detections: {result.total_detections}")
            print(f"  Confidence Score: {float(result.confidence_score) * 100:.2f}%")
            print(f"  Processing Device: {result.processing_device}")
            print(f"  Created At: {result.created_at}")
            
            if result.all_detections:
                print(f"  All Detections:")
                for i, detection in enumerate(result.all_detections, 1):
                    species = detection.get('species', 'Unknown')
                    confidence = detection.get('confidence', 0.0)
                    bbox = detection.get('bounding_box', {})
                    print(f"    {i}. {species}: {confidence * 100:.2f}% "
                          f"(bbox: x={bbox.get('x', 0)}, y={bbox.get('y', 0)}, "
                          f"w={bbox.get('width', 0)}, h={bbox.get('height', 0)})")
            
            print(f"  Image File: {result.image_upload.image_file.name if result.image_upload.image_file else 'N/A'}")
            print()
    else:
        print("No v121 results found")
        print()

    print("=" * 80)
    print("V123 MODEL RESULTS")
    print("=" * 80)
    print()

    if v123_results.exists():
        for result in v123_results:
            print(f"Image Title: {result.image_upload.title}")
            print(f"  Model Used: {result.ai_model_used}")
            print(f"  Detected Species: {result.detected_species}")
            print(f"  Total Detections: {result.total_detections}")
            print(f"  Confidence Score: {float(result.confidence_score) * 100:.2f}%")
            print(f"  Processing Device: {result.processing_device}")
            print(f"  Created At: {result.created_at}")
            
            if result.all_detections:
                print(f"  All Detections:")
                for i, detection in enumerate(result.all_detections, 1):
                    species = detection.get('species', 'Unknown')
                    confidence = detection.get('confidence', 0.0)
                    bbox = detection.get('bounding_box', {})
                    print(f"    {i}. {species}: {confidence * 100:.2f}% "
                          f"(bbox: x={bbox.get('x', 0)}, y={bbox.get('y', 0)}, "
                          f"w={bbox.get('width', 0)}, h={bbox.get('height', 0)})")
            
            print(f"  Image File: {result.image_upload.image_file.name if result.image_upload.image_file else 'N/A'}")
            print()
    else:
        print("No v123 results found")
        print()

    # Side-by-side comparison if same image was processed with both models
    print("=" * 80)
    print("SIDE-BY-SIDE COMPARISON (Same Images)")
    print("=" * 80)
    print()

    # Find images that have both v121 and v123 in title (or similar base name)
    # Extract base image names (remove v121/v123 suffix)
    v121_base_names = {}
    for img in v121_images:
        base = img.title.replace('v121', '').replace('V121', '').strip()
        v121_base_names[base] = img

    v123_base_names = {}
    for img in v123_images:
        base = img.title.replace('v123', '').replace('V123', '').strip()
        v123_base_names[base] = img

    # Find matching base names
    matching_bases = set(v121_base_names.keys()) & set(v123_base_names.keys())

    if matching_bases:
        for base_name in sorted(matching_bases):
            v121_img = v121_base_names[base_name]
            v123_img = v123_base_names[base_name]
            
            v121_result = ProcessingResult.objects.filter(image_upload=v121_img).first()
            v123_result = ProcessingResult.objects.filter(image_upload=v123_img).first()
            
            if v121_result and v123_result:
                print(f"Image: {base_name}")
                print("-" * 80)
                print(f"V121 Results:")
                print(f"  Species: {v121_result.detected_species}")
                print(f"  Count: {v121_result.total_detections}")
                print(f"  Confidence: {float(v121_result.confidence_score) * 100:.2f}%")
                print(f"  Model: {v121_result.ai_model_used}")
                
                print(f"\nV123 Results:")
                print(f"  Species: {v123_result.detected_species}")
                print(f"  Count: {v123_result.total_detections}")
                print(f"  Confidence: {float(v123_result.confidence_score) * 100:.2f}%")
                print(f"  Model: {v123_result.ai_model_used}")
                
                # Compare detections
                if v121_result.all_detections and v123_result.all_detections:
                    print(f"\n  Detection Details:")
                    print(f"    V121: {len(v121_result.all_detections)} detections")
                    for det in v121_result.all_detections:
                        print(f"      - {det.get('species', 'Unknown')}: {det.get('confidence', 0) * 100:.2f}%")
                    
                    print(f"    V123: {len(v123_result.all_detections)} detections")
                    for det in v123_result.all_detections:
                        print(f"      - {det.get('species', 'Unknown')}: {det.get('confidence', 0) * 100:.2f}%")
                
                print()
    else:
        print("No matching base image names found for side-by-side comparison")
        print("(Images need to have same base name with v121/v123 suffix)")
        print()

    # Summary statistics
    print("=" * 80)
    print("SUMMARY STATISTICS")
    print("=" * 80)
    print()

    if v121_results.exists():
        v121_confidences = [float(r.confidence_score) * 100 for r in v121_results]
        v121_avg_conf = sum(v121_confidences) / len(v121_confidences) if v121_confidences else 0
        v121_total_detections = sum(r.total_detections for r in v121_results)
        
        print(f"V121 Model:")
        print(f"  Total Results: {v121_results.count()}")
        print(f"  Average Confidence: {v121_avg_conf:.2f}%")
        print(f"  Total Birds Detected: {v121_total_detections}")
        print(f"  Average per Image: {v121_total_detections / v121_results.count():.2f}" if v121_results.count() > 0 else "")
        print()

    if v123_results.exists():
        v123_confidences = [float(r.confidence_score) * 100 for r in v123_results]
        v123_avg_conf = sum(v123_confidences) / len(v123_confidences) if v123_confidences else 0
        v123_total_detections = sum(r.total_detections for r in v123_results)
        
        print(f"V123 Model:")
        print(f"  Total Results: {v123_results.count()}")
        print(f"  Average Confidence: {v123_avg_conf:.2f}%")
        print(f"  Total Birds Detected: {v123_total_detections}")
        print(f"  Average per Image: {v123_total_detections / v123_results.count():.2f}" if v123_results.count() > 0 else "")
        print()

    # Export to CSV option
    print("=" * 80)
    print("EXPORT OPTIONS")
    print("=" * 80)
    print()
    print("To export results to CSV, you can use Django shell:")
    print("  python manage.py shell")
    print()
    print("Then run:")
    print("  from apps.image_processing.models import ProcessingResult, ImageUpload")
    print("  import csv")
    print("  results = ProcessingResult.objects.filter(image_upload__title__icontains='v121')")
    print("  # ... export logic")
    print()


if __name__ == "__main__":
    compare_model_results()






