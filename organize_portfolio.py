#!/usr/bin/env python3
"""
organize_portfolio.py
=====================
Script untuk:
1. Mendistribusikan file .txt dari OUTPUT_EXTRACTED ke folder client yang sesuai
2. Me-rename file .webp di folder client dengan format: namaclient_daerah_bulan_tahun_counter.webp

Usage:
    python organize_portfolio.py --dry-run     # Preview tanpa perubahan
    python organize_portfolio.py --execute     # Jalankan perubahan
"""

import os
import re
import sys
import shutil
import json
from pathlib import Path
from collections import defaultdict

# ============================================================
# KONFIGURASI
# ============================================================
BASE_DIR = Path(r"d:\Suba Arch Categorized Portofolio\Hasil")
OUTPUT_EXTRACTED = BASE_DIR / "OUTPUT_EXTRACTED"
CATEGORY_DIRS = [
    BASE_DIR / "HUNIAN",
    BASE_DIR / "KOMERSIAL",
    BASE_DIR / "BANGUNAN PUBLIK",
    BASE_DIR / "INTERIOR ONLY",
    BASE_DIR / "PERUMAHAN",
    BASE_DIR / "UNCATEGORIZE",
    BASE_DIR / "INDUSTRI",
]

# Bulan mapping Indonesian
BULAN_MAP = {
    "januari": "Januari", "februari": "Februari", "maret": "Maret",
    "april": "April", "mei": "Mei", "juni": "Juni",
    "juli": "Juli", "agustus": "Agustus", "september": "September",
    "oktober": "Oktober", "november": "November", "desember": "Desember",
    "jan": "Januari", "feb": "Februari", "mar": "Maret",
    "apr": "April", "may": "Mei", "jun": "Juni",
    "jul": "Juli", "aug": "Agustus", "sep": "September", "sept": "September",
    "okt": "Oktober", "nov": "November", "des": "Desember", "dec": "Desember",
}

# ============================================================
# PARSING FUNCTIONS
# ============================================================

def parse_txt_file(txt_path):
    """Parse file txt dan extract informasi client."""
    info = {
        "nama_client": "",
        "daerah": "",
        "tahun": "",
        "bulan": "",
        "gaya_desain": "",
    }
    try:
        with open(txt_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        patterns = {
            "nama_client": r"Nama Client\s*:\s*(.+)",
            "daerah": r"Daerah\s*:\s*(.+)",
            "tahun": r"Tahun\s*:\s*(.+)",
            "bulan": r"Bulan\s*:\s*(.+)",
            "gaya_desain": r"Gaya Desain\s*:\s*(.+)",
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                val = match.group(1).strip()
                if val and val != "[tidak ditemukan]":
                    info[key] = val
    except Exception as e:
        print(f"  [ERROR] Gagal parse {txt_path}: {e}")
    
    return info


def normalize_client_name(name):
    """Normalisasi nama client untuk matching."""
    # Remove prefix umum: K, P, Bp, Bp., Bpk, Bpk., Bu, Bu., Ibu, Ibu., Pa, Pa., Pak, N
    name = name.strip()
    # Remove common prefixes
    prefixes = [
        r'^Bpk\.\s*', r'^Bpk\s+', r'^Bp\.\s*', r'^Bp\s+',
        r'^Ibu\.\s*', r'^Ibu\s+', r'^Bu\.\s*', r'^Bu\s+',
        r'^Pak\s+', r'^Pa\.\s*', r'^Pa\s+',
        r'^K\s+', r'^P\s+', r'^N\s+',
    ]
    cleaned = name
    for prefix in prefixes:
        cleaned = re.sub(prefix, '', cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()


def extract_info_from_folder_name(folder_name):
    """Extract info (client, daerah, tahun, bulan) dari nama folder client."""
    info = {"nama_client": "", "daerah": "", "tahun": "", "bulan": ""}
    
    # Pola umum: "Bp Adrian_Depok_2021_Jan" atau "IBU ROSPITA_PREMIUM_AMERICAN CLASSIC"
    # atau "BP IRWIN_TANGSEL_2025_MARET"
    parts = re.split(r'[_]', folder_name)
    
    if len(parts) >= 1:
        info["nama_client"] = parts[0].strip()
    
    # Cari tahun (4 digit angka)
    for part in parts:
        part = part.strip()
        if re.match(r'^\d{4}$', part):
            info["tahun"] = part
        # Cari bulan
        elif part.lower() in BULAN_MAP:
            info["bulan"] = BULAN_MAP[part.lower()]
        # Bulan dari nama folder format "1. JANUARI", etc
        elif re.match(r'^\d+\.\s*\w+$', part):
            month_match = re.search(r'[A-Za-z]+', part)
            if month_match and month_match.group().lower() in BULAN_MAP:
                info["bulan"] = BULAN_MAP[month_match.group().lower()]
        # Jika bukan tahun/bulan, mungkin daerah
        elif part and part not in ["PREMIUM", "FASAD", "Type 2"] and not re.match(r'^\d+', part):
            if not info["daerah"]:
                info["daerah"] = part
    
    return info


def get_all_client_folders():
    """Scan semua folder client di semua kategori."""
    client_folders = []
    
    for cat_dir in CATEGORY_DIRS:
        if not cat_dir.exists():
            continue
        # Walk through all subdirectories
        for root, dirs, files in os.walk(cat_dir):
            root_path = Path(root)
            # Skip WM folders and too-deep structures
            if root_path.name == "WM" or root_path.name in ["ext", "int", "EKSTERIOR", "INTERIOR"]:
                continue
            # Check if this folder contains webp files or is a client folder
            has_webp = any(f.endswith('.webp') for f in files)
            has_sub_with_webp = any(
                d in ["ext", "int", "EKSTERIOR", "INTERIOR"] for d in dirs
            )
            # Calculate depth relative to category
            rel = root_path.relative_to(cat_dir)
            depth = len(rel.parts)
            
            if depth >= 1 and (has_webp or has_sub_with_webp or depth <= 3):
                client_folders.append({
                    "path": root_path,
                    "name": root_path.name,
                    "category": cat_dir.name,
                    "rel_path": str(rel),
                })
    
    return client_folders


def find_matching_folders(client_name, client_folders):
    """Cari folder yang cocok dengan nama client."""
    normalized = normalize_client_name(client_name).lower()
    if not normalized or len(normalized) < 2:
        return []
    
    matches = []
    
    for folder in client_folders:
        folder_name_lower = folder["name"].lower()
        # Normalize folder name too
        folder_normalized = normalize_client_name(folder["name"]).lower()
        
        # Exact match (normalized)
        if normalized == folder_normalized:
            matches.append({"folder": folder, "score": 100, "match_type": "exact"})
            continue
        
        # Nama client ada di nama folder (case-insensitive)
        if normalized in folder_name_lower or normalized in folder_normalized:
            matches.append({"folder": folder, "score": 80, "match_type": "contains"})
            continue
        
        # Split dan cek bagian-bagian folder name
        folder_parts = re.split(r'[\s_]+', folder_name_lower)
        client_parts = normalized.split()
        
        # Cek apakah semua kata dari client ada di folder name
        if all(cp in folder_name_lower for cp in client_parts):
            matches.append({"folder": folder, "score": 70, "match_type": "all_parts"})
            continue
    
    # Sort by score descending
    matches.sort(key=lambda x: x["score"], reverse=True)
    return matches


def get_all_txt_files():
    """Scan semua file txt di OUTPUT_EXTRACTED, skip duplikat (_1, _2, etc)."""
    txt_files = []
    
    for root, dirs, files in os.walk(OUTPUT_EXTRACTED):
        for f in files:
            if not f.endswith('.txt'):
                continue
            # Skip _SUMMARY.json
            if f.startswith('_'):
                continue
            
            # Skip duplicates (_1, _2, etc) - hanya proses file utama
            stem = Path(f).stem
            if re.search(r'_\d+$', stem):
                continue
            
            txt_files.append(Path(root) / f)
    
    return txt_files


def get_webp_files_in_folder(folder_path):
    """Dapatkan semua file webp dalam folder (termasuk subfolder ext, int, dll)."""
    webp_files = []
    for root, dirs, files in os.walk(folder_path):
        # Skip WM folders (sudah di-rename)
        if Path(root).name == "WM":
            continue
        for f in files:
            if f.lower().endswith('.webp'):
                webp_files.append(Path(root) / f)
    return webp_files


def build_new_webp_name(client_info, subfolder_name, index, total, original_name):
    """Bangun nama baru untuk file webp.
    Format: namaclient_subfolder_bulan_tahun[_counter].webp
    """
    parts = []
    
    # Nama client
    nama = client_info.get("nama_client", "")
    if nama:
        nama = normalize_client_name(nama)
        nama = re.sub(r'[^\w\s]', '', nama).strip()
        nama = nama.replace(' ', '_')
        parts.append(nama)
    
    # Subfolder (e.g., 'dapur')
    if subfolder_name:
        sub = re.sub(r'[^\w\s]', '', subfolder_name).strip()
        sub = sub.replace(' ', '_')
        parts.append(sub)
    
    # Daerah (optional, kept for backward compatibility)
    daerah = client_info.get("daerah", "")
    if daerah and daerah != "[tidak ditemukan]":
        daerah = re.sub(r'[^\w\s]', '', daerah).strip()
        daerah = daerah.replace(' ', '_')
        parts.append(daerah)
    
    # Bulan
    bulan = client_info.get("bulan", "")
    if bulan:
        parts.append(bulan)
    
    # Tahun
    tahun = client_info.get("tahun", "")
    if tahun:
        parts.append(str(tahun))
    
    if not parts:
        return original_name
    
    # Counter only when multiple files in same folder
    counter = f"_{index+1}" if total > 1 else ""
    
    new_name = "_".join(parts) + counter + ".webp"
    return new_name


# ============================================================
# MAIN LOGIC
# ============================================================

def run(dry_run=True):
    print("=" * 70)
    print("  ORGANIZE PORTFOLIO SCRIPT")
    print(f"  Mode: {'DRY RUN (preview only)' if dry_run else 'EXECUTE (melakukan perubahan!)'}")
    print("=" * 70)
    print()
    
    # ---- Step 1: Collect data ----
    print("[1/4] Scanning folder client di semua kategori...")
    client_folders = get_all_client_folders()
    print(f"       Ditemukan {len(client_folders)} potential client folders")
    print()
    
    print("[2/4] Scanning file TXT di OUTPUT_EXTRACTED...")
    txt_files = get_all_txt_files()
    print(f"       Ditemukan {len(txt_files)} file txt (tanpa duplikat)")
    print()
    
    # ---- Step 2: Distribute TXT files ----
    print("[3/4] Matching & mendistribusikan TXT ke folder client...")
    print("-" * 70)
    
    matched_count = 0
    no_match_count = 0
    multi_match_count = 0
    copy_operations = []
    no_match_list = []
    
    for txt_path in txt_files:
        # Extract client name from filename
        client_name = txt_path.stem
        
        # Parse txt for additional info
        txt_info = parse_txt_file(txt_path)
        
        # Use nama_client from txt if available, else use filename
        search_name = txt_info["nama_client"] if txt_info["nama_client"] else client_name
        
        # Find matching folders
        matches = find_matching_folders(search_name, client_folders)
        
        if not matches:
            # Juga coba dengan nama file langsung
            if search_name != client_name:
                matches = find_matching_folders(client_name, client_folders)
        
        if not matches:
            no_match_count += 1
            no_match_list.append(f"  ✗ {txt_path.relative_to(OUTPUT_EXTRACTED)} → [{search_name}] → TIDAK DITEMUKAN")
        elif len(matches) == 1:
            matched_count += 1
            dest = matches[0]["folder"]["path"]
            copy_operations.append((txt_path, dest / txt_path.name, txt_info))
            print(f"  ✓ {client_name} → {matches[0]['folder']['rel_path']} ({matches[0]['folder']['category']})")
        else:
            multi_match_count += 1
            matched_count += 1
            # Copy ke semua matching folders
            for m in matches:
                dest = m["folder"]["path"]
                copy_operations.append((txt_path, dest / txt_path.name, txt_info))
            folder_names = ", ".join([m['folder']['name'] for m in matches[:3]])
            print(f"  ⚡ {client_name} → {len(matches)} matches: {folder_names}...")
    
    print()
    if no_match_list:
        print(f"  File tanpa match ({no_match_count}):")
        for item in no_match_list[:30]:
            print(item)
        if len(no_match_list) > 30:
            print(f"  ... dan {len(no_match_list) - 30} lainnya")
    
    print()
    print(f"  Summary: {matched_count} matched, {no_match_count} no match, {multi_match_count} multi-match")
    print(f"  Total operasi copy: {len(copy_operations)}")
    print()
    
    # Execute copy
    if not dry_run and copy_operations:
        print("  Executing copy operations...")
        success = 0
        for src, dst, _ in copy_operations:
            try:
                shutil.copy2(str(src), str(dst))
                success += 1
            except Exception as e:
                print(f"  [ERROR] Copy {src.name} → {dst.parent.name}: {e}")
        print(f"  ✓ {success}/{len(copy_operations)} files copied successfully")
    print()
    
    # ---- Step 3: Rename WEBP files ----
    print("[4/4] Rename WEBP files di folder client...")
    print("-" * 70)
    
    rename_operations = []
    folders_processed = set()
    
    # Process folders yang sudah ada txt info
    txt_info_cache = {}
    for _, dst, info in copy_operations:
        folder = dst.parent
        if str(folder) not in txt_info_cache or (info["daerah"] and not txt_info_cache[str(folder)].get("daerah")):
            txt_info_cache[str(folder)] = info
    
    # Juga check existing txt files in client folders
    for folder_data in client_folders:
        folder = folder_data["path"]
        folder_key = str(folder)
        
        # Skip jika sudah di-process
        if folder_key in folders_processed:
            continue
        
        webp_files = get_webp_files_in_folder(folder)
        if not webp_files:
            continue
        
        folders_processed.add(folder_key)
        
        # Get client info
        client_info = txt_info_cache.get(folder_key, None)
        
        if not client_info:
            # Try to find existing txt in folder
            txt_in_folder = list(folder.glob("*.txt"))
            if txt_in_folder:
                client_info = parse_txt_file(txt_in_folder[0])
        
        if not client_info or not client_info.get("nama_client"):
            # Extract from folder name
            client_info = extract_info_from_folder_name(folder.name)
        
        if not client_info.get("nama_client"):
            continue
        
        # Rename webp files
        for i, webp_path in enumerate(sorted(webp_files)):
            old_name = webp_path.name
            # Subfolder is the immediate parent folder name (e.g., 'dapur')
            subfolder = webp_path.parent.name
            new_name = build_new_webp_name(client_info, subfolder, i, len(webp_files), old_name)
            
            if old_name == new_name:
                continue
            
            new_path = webp_path.parent / new_name
            
            # Avoid conflicts
            if new_path.exists() and new_path != webp_path:
                stem = Path(new_name).stem
                counter = 1
                while new_path.exists():
                    new_name = f"{stem}_{counter}.webp"
                    new_path = webp_path.parent / new_name
                    counter += 1
            
            rename_operations.append((webp_path, new_path))
        
        if webp_files:
            sample_new = build_new_webp_name(client_info, folder.name, 0, len(webp_files), webp_files[0].name)
            print(f"  📁 {folder.name} ({len(webp_files)} webp)")
            print(f"     Contoh: {webp_files[0].name} → {sample_new}")
    
    print()
    print(f"  Total rename operations: {len(rename_operations)}")
    print()
    
    # Execute rename
    if not dry_run and rename_operations:
        print("  Executing rename operations...")
        success = 0
        for old_path, new_path in rename_operations:
            try:
                old_path.rename(new_path)
                success += 1
            except Exception as e:
                print(f"  [ERROR] Rename {old_path.name}: {e}")
        print(f"  ✓ {success}/{len(rename_operations)} files renamed successfully")
    
    print()
    print("=" * 70)
    if dry_run:
        print("  DRY RUN selesai. Jalankan dengan --execute untuk melakukan perubahan.")
    else:
        print("  SELESAI! Semua operasi telah dilakukan.")
    print("=" * 70)
    
    return {
        "txt_matched": matched_count,
        "txt_no_match": no_match_count,
        "copy_ops": len(copy_operations),
        "rename_ops": len(rename_operations),
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python organize_portfolio.py --dry-run|--execute")
        print("  --dry-run   Preview perubahan tanpa mengeksekusi")
        print("  --execute   Jalankan perubahan")
        sys.exit(1)
    
    mode = sys.argv[1].lower()
    if mode == "--dry-run":
        run(dry_run=True)
    elif mode == "--execute":
        confirm = input("⚠️  PERINGATAN: Ini akan melakukan perubahan pada file. Lanjutkan? (y/n): ")
        if confirm.lower() == 'y':
            run(dry_run=False)
        else:
            print("Dibatalkan.")
    else:
        print(f"Unknown mode: {mode}")
        print("Gunakan --dry-run atau --execute")
        sys.exit(1)
