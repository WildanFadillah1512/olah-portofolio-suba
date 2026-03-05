import os
import argparse
from pathlib import Path
from PIL import Image


import io

def get_target_file_size(img, quality):
    buffer = io.BytesIO()
    img.save(buffer, format="webp", quality=quality)
    return buffer.tell()

def save_webp_under_size(img, output_path, max_size_kb=200):
    max_size_bytes = max_size_kb * 1024
    low, high = 1, 100
    best_quality = 80 # Default start
    
    # Binary search for optimal quality
    for _ in range(7):
        mid = (low + high) // 2
        size = get_target_file_size(img, mid)
        if size <= max_size_bytes:
            best_quality = mid
            low = mid + 1
        else:
            high = mid - 1
            
    # Final save
    img.save(output_path, "webp", quality=best_quality)

def apply_watermark(img, logo_path):
    # Open the watermark logo
    try:
        logo = Image.open(logo_path).convert("RGBA")
    except Exception as e:
        print(f"Error loading logo: {e}")
        return img
    
    # Determine logo target size (e.g. 20% of image width)
    img_w, img_h = img.size
    target_logo_w = int(img_w * 0.2)
    logo_ratio = logo.height / logo.width
    target_logo_h = int(target_logo_w * logo_ratio)
    
    logo = logo.resize((target_logo_w, target_logo_h), Image.Resampling.LANCZOS)
    
    # The user requested to place the watermark in the middle left.
    position = (int(img_w * 0.05), (img_h - target_logo_h) // 2)
    
    # Create a new image for the composite
    if img.mode != "RGBA":
        img = img.convert("RGBA")
        
    transparent = Image.new('RGBA', img.size, (0,0,0,0))
    transparent.paste(img, (0,0))
    transparent.paste(logo, position, mask=logo)
    
    # Convert back to RGB for webp saving
    return transparent.convert("RGB")

def process_directory(src_dir, dest_dir, logo_path, only_folders=None):
    extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff'}
    skip_folders = ["hasil", "contoh", "output_extracted"]
    
    for root, dirs, files in os.walk(src_dir):
        # Skip output folder, contoh folder, and already processed folders
        if any(skip in root.lower() for skip in skip_folders):
            continue
        
        # If only_folders is set, check if current path is inside one of the allowed folders
        if only_folders:
            rel_from_src = os.path.relpath(root, src_dir)
            # Allow the src_dir root itself (so os.walk can descend)
            if rel_from_src != ".":
                top_folder = rel_from_src.split(os.sep)[0]
                if top_folder.lower() not in [f.lower() for f in only_folders]:
                    continue
            
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext in extensions:
                src_path = os.path.join(root, file)
                rel_path = os.path.relpath(src_path, src_dir)
                dest_path = os.path.join(dest_dir, rel_path)
                
                # Change extension to .webp
                dest_path = os.path.splitext(dest_path)[0] + ".webp"
                
                # Skip if already exists
                if os.path.exists(dest_path):
                    print(f"Skipping (already exists): {rel_path}")
                    continue
                
                # Create directories
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                
                print(f"Processing: {rel_path}")
                try:
                    with Image.open(src_path) as img:
                        # Correct orientation
                        img = apply_watermark(img, logo_path)
                        save_webp_under_size(img, dest_path, max_size_kb=200)
                except Exception as e:
                    print(f"Failed to process {src_path}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", type=str, default="HUNIAN", help="Source directory")
    parser.add_argument("--dst", type=str, default=r"Hasil\HUNIAN", help="Destination directory")
    parser.add_argument("--logo", type=str, default=r"contoh\logo-suba.png", help="Logo path")
    args = parser.parse_args()
    
    # Subfolder Kontemporer yang BELUM diproses
    # (yang sudah selesai di-skip karena disambut langsung per subfolder)
    
    # Subfolder Kontemporer yang BELUM diproses:
    kontemporer_pending = [
        "P Tenten Depok",
        "IBU BUNGA_PREMIUM_BOGOR_KONTEMPORER",
        "P Rosan Bandung",
        "P Viktor_NTT_Fasad",
        "P Yuda_Yogyakarta",
        "PAK ROSAN_BANDUNG_FASAD KONTEMPORER",
        "PAK TENTEN&IBU KARINA_DEPOK_2025_FEB",
        "PAK VIKTOR_NTT_2025_FEB",
    ]
    
    if not os.path.exists(args.dst):
        os.makedirs(args.dst)
    
    print("=" * 60)
    print("Processing HUNIAN folder - remaining unprocessed items")
    print("=" * 60)
    
    # 1. Proses subfolder Kontemporer yang belum selesai
    kontemporer_src = os.path.join(args.src, "Kontemporer")
    kontemporer_dst = os.path.join(args.dst, "Kontemporer")
    
    for subfolder in kontemporer_pending:
        sub_src = os.path.join(kontemporer_src, subfolder)
        sub_dst = os.path.join(kontemporer_dst, subfolder)
        if os.path.exists(sub_src):
            print(f"\n--- Processing Kontemporer/{subfolder} ---")
            process_directory(sub_src, sub_dst, args.logo)
        else:
            print(f"\n--- SKIP (not found): Kontemporer/{subfolder} ---")
    
    # 2. Proses style folders yang belum diproses sama sekali
    remaining_styles = ["Minimalis", "Modern", "Santorini", "Scandinavian", "Tropis", "Villa"]
    
    for style in remaining_styles:
        style_src = os.path.join(args.src, style)
        style_dst = os.path.join(args.dst, style)
        if os.path.exists(style_src):
            print(f"\n{'=' * 60}")
            print(f"Processing style: {style}")
            print(f"{'=' * 60}")
            process_directory(style_src, style_dst, args.logo)
        else:
            print(f"\n--- SKIP (not found): {style} ---")
    
    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)
