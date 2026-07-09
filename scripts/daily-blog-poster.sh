#!/bin/bash
# 블로그 일일 자동 포스팅 — 드라마 글 생성 + API 발행
set -e
cd /root/blog-content

echo "=== 📝 드라마 글 5개 생성 ==="
python3 daily_drama_generator.py

echo ""
echo "=== 🚀 Blogger API 발행 ==="
python3 blogger_oauth_poster.py

echo ""
echo "=== ✅ 완료 ==="
