#!/usr/bin/env python3
"""
Convert yt-dlp SRT subtitle files to clean plain text.
Strips SRT numbering, timestamps, and HTML tags.

Usage: python3 srt_to_txt.py <input_dir> [output_dir]
  input_dir: directory containing .ko.srt / .en.srt files
  output_dir: default = <input_dir>_txt/

Output: One .txt file per video (same basename without .ko.srt)
"""
import os, re, sys

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    base = sys.argv[1]
    txt_dir = sys.argv[2] if len(sys.argv) > 2 else base.rstrip('/') + '_txt'
    os.makedirs(txt_dir, exist_ok=True)

    pattern = re.compile(r'\d+\n\d{2}:\d{2}:\d{2}[,\\.]\d+ --> .*?\n')
    html_tag = re.compile(r'<[^>]+>')

    count = total_chars = 0
    for fname in sorted(os.listdir(base)):
        if fname.endswith('.ko.srt') or fname.endswith('.en.srt'):
            src = os.path.join(base, fname)
            dst_name = fname.replace('.ko.srt', '.txt').replace('.en.srt', '.txt')
            dst = os.path.join(txt_dir, dst_name)

            with open(src, 'r', encoding='utf-8') as f:
                text = f.read()

            text = pattern.sub('', text)
            text = html_tag.sub('', text)
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            clean = '\n'.join(lines)

            with open(dst, 'w', encoding='utf-8') as f:
                f.write(clean)

            count += 1
            total_chars += len(clean)

    print(f"Converted {count} files, {total_chars:,} chars → {txt_dir}")

if __name__ == '__main__':
    main()
