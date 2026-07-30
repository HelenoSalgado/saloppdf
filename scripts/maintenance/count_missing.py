import os

pdf_dir = 'data/pdfs'
cache_dir = 'output/.mineru_cache'

# Recursively find all PDFs
all_pdfs = []
for root, _, files in os.walk(pdf_dir):
    for f in files:
        if f.lower().endswith('.pdf'):
            # Store the name without extension
            all_pdfs.append(os.path.splitext(f)[0])

# Existing cache folders
existing_cache = set()
if os.path.exists(cache_dir):
    existing_cache = set(os.listdir(cache_dir))

missing_in_cache = [pdf for pdf in all_pdfs if pdf not in existing_cache]

# Some folders might exist but be incomplete.
# Check if they have the .md file in hybrid_auto
incomplete_cache = []
for pdf in all_pdfs:
    if pdf in existing_cache:
        md_path = os.path.join(cache_dir, pdf, 'hybrid_auto', f"{pdf}.md")
        if not os.path.exists(md_path):
            incomplete_cache.append(pdf)

print(f"Total PDFs found: {len(all_pdfs)}")
print(f"Total entries in .mineru_cache: {len(existing_cache)}")
print(f"PDFs missing from cache: {len(missing_in_cache)}")
print(f"PDFs with incomplete cache (missing .md): {len(incomplete_cache)}")

# Write missing/incomplete list to a file for reference
with open('missing_conversions.txt', 'w') as f:
    f.write("--- Missing PDFs ---\n")
    for pdf in sorted(missing_in_cache):
        f.write(f"{pdf}\n")
    f.write("\n--- Incomplete PDFs (missing .md) ---\n")
    for pdf in sorted(incomplete_cache):
        f.write(f"{pdf}\n")

print("\nSaved detailed list to missing_conversions.txt")
