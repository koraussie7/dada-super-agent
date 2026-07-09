# Batch YouTube Channel Analysis Guide

## Full Workflow (from channel URL to AI reports)

### 1. Get all video IDs and titles
```bash
yt-dlp --flat-playlist --print "%(id)s|%(title)s" \
  "https://www.youtube.com/@CHANNEL_NAME/videos" \
  > /tmp/channel_videos.txt
```

### 2. Filter/sort into categories
```bash
# Keywords for each category
grep -i "매매\|trading\|strategy\|backtest\|분석" /tmp/channel_videos.txt > /tmp/trading_videos.txt
grep -i "코딩\|api\|설정\|개발\|python" /tmp/channel_videos.txt > /tmp/coding_videos.txt

# Extract just IDs for each category
cut -d'|' -f1 /tmp/trading_videos.txt > /tmp/trading_ids.txt
```

### 3. Download Korean auto-generated subtitles
```bash
yt-dlp --batch-file /tmp/trading_ids.txt \
  --write-auto-subs --sub-langs ko --skip-download --convert-subs srt \
  --output "/tmp/transcripts/trading/%(id)s" \
  --quiet --no-warnings
```

Verify: `ls /tmp/transcripts/trading/*.ko.srt | wc -l` should match the ID count.

### 4. Convert SRT → clean text
```bash
python3 SKILL_DIR/scripts/srt_to_txt.py /tmp/transcripts/trading
```
Output goes to `/tmp/transcripts/trading_txt/`.

### 5. Build ID→title mapping for the AI
```bash
# From the full list, extract only the IDs in our batch
grep -f /tmp/trading_ids.txt /tmp/channel_videos.txt > /tmp/trading_titles.txt
```

This creates lines like: `VIDEO_ID|Video title here`

### 6. Delegate analysis via parallel subagents
Each category gets its own subagent. The subagent prompt should include:
- The mapping file path (ID→title)
- The text files directory
- Specific analysis items to extract
- Output path for the report

**Example subagent prompt structure:**
```
분석 요청: 유튜브 채널 @CHANNEL의 [CATEGORY] 영상 N개 한국어 자막 분석  
파일 위치: /tmp/transcripts/CATEGORY_txt/ (파일명 = YouTube 비디오 ID)  
분석 항목:  
1. [항목1]  
2. [항목2]  
결과를 /path/to/CATEGORY_report.md 에 저장
```

### Subtitles availability check
```bash
# Check a sample video
yt-dlp --list-subs "https://youtube.com/watch?v=VIDEO_ID" | grep "Available" -A 20

# Many Korean channels have auto-generated CC (11 tracks = ko auto + translations)
# Most English channels have en auto-generated
# If no auto subs exist, fall back to Whisper STT (much slower)
```

### yt-dlp subtitle language codes
| Code | Description |
|------|-------------|
| `ko` | Korean (auto-generated if no manual) |
| `en` | English (auto-generated if no manual) |
| `a.KR` | Korean auto-generated (alternative format) |
| `a.US` | English auto-generated (alternative format) |

Use just `ko` or `en` — yt-dlp resolves the correct auto-generated track.

### ⏱ Pre-check: confirm subtitle availability before batch download
Always sample 3–5 videos before downloading all subtitles. One command tells you everything:

```bash
for id in VIDEO_ID1 VIDEO_ID2 VIDEO_ID3; do
    count=$(yt-dlp --quiet --list-subs "https://youtube.com/watch?v=$id" 2>&1 | grep -cE "Available|ko|en|a-KR|a-US" || echo 0)
    echo "$id: $count subtitle tracks"
done
```

**Pattern from practice:** Korean channels with 8K+ subscribers almost always have Korean auto-generated subtitles (`ko`). If 3/3 sample videos show 11 tracks, the remaining 90+ videos will too — no need to check individually.

### 📏 Estimate total content volume
After getting the ID list, check approximate total transcript size:
```bash
# Rough: 10 min video ≈ 8-12KB Korean auto-generated SRT
# 100 videos × 10 min ≈ 700KB-1.2MB raw SRT → 300-500KB clean text
# Or run the first 10 videos, measure, then extrapolate
```
For 93 videos (1.85M clean chars ≈ 460K tokens), two parallel delegate_tasks at 130s each handled it comfortably.

### 🔑 Korean keyword categorization
When filtering videos by topic from a Korean stock/coding channel, these grep patterns work:

```bash
# Trading analysis keywords
grep -i "매매분석\|분석\|트레이딩\|trading\|AI.*stock\|백테스트\|backtest\|성과\|performance\|전략\|strategy\|지지저항\|프로그램매매\|수급\|ML\|모델\|예측\|XGBoost\|EDA\|감성" 

# Coding/tutorial keywords
grep -i "API\|REST\|코딩\|설정\|개발\|python\|파이썬\|주문\|조건검색\|WebSocket\|실시간\|강의\|기초\|Demo\|실전"
```

The `-i` flag catches both Korean and English terms. Pipe through `awk -F'|' '{print $1}'` to extract just video IDs for the batch file.

### 📋 Subagent prompt structure (battle-tested)
From a real session analyzing 93 videos (68 coding + 25 trading), this prompt structure worked:

**Context field:**
```
유튜브 채널 @CHANNELNAME의 [CATEGORY] 영상 N개 한국어 자막 분석.
파일 위치: /path/to/transcripts/CATEGORY_txt/
각 .txt 파일이 영상 하나의 전체 한국어 자막입니다.
[채널 컨텍스트 — 구독자 수, 크리에이터 배경]
```

**Goal field:** should include:
1. A numbered list of 5-6 specific analysis items (e.g., API별 정리, 시스템 아키텍처, 핵심 코드 패턴, 핵심 전략, AI/ML 활용, 추천 학습 순서)
2. A complete `파일명(영상ID) → 제목` mapping (paste ~20-30 lines directly in the goal)
3. Output file path: `결과를 /path/to/CATEGORY_report.md 에 저장해주세요`

**Toolsets:** `["terminal", "file"]` — subagents need `read_file` to read transcript `.txt` files and `write_file`/`terminal` to save the report.

### ✅ Post-analysis verification
```bash
# Check both report files exist and have content
wc -l /path/to/*_report.md
# Total tokens consumed (from subagent output summaries)
# ~830K input + ~11K output per category for 68 videos
```

### Known limitations
- Channels with disabled subtitles cannot be analyzed this way → Whisper fallback needed
- Very long videos (>2h) may have truncated auto-generated captions
- yt-dlp without JS runtime will warn but subtitle downloads still work
- Korean auto-generated CC quality is generally good for speech but may miss specialized terminology (API names, English code terms in Korean speech)
- `execute_code` is blocked in cron/restricted contexts — use `write_file` + `terminal('python3 << PYEOF')` heredoc instead
- Total token budget: ~1.8M chars ≈ 460K tokens cleaned text. For 100+ videos, parallel subagents with `toolsets: ["terminal", "file"]` are essential — loading all transcripts into the parent context would exceed context limits
