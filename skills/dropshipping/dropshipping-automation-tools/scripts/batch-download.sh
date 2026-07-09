#!/usr/bin/env bash
# Batch download YouTube videos for election shorts
# Usage: bash scripts/batch-download.sh

SRC_DIR="$HOME/election_sources"
mkdir -p "$SRC_DIR"

# Video IDs: name:vid
VIDEOS=(
  "1_korea_debate:uQu6_e_DrSE"
  "2_2000mules:D_3BxatG55U"
  "3_la_hidden_camera:NJ9s1z8RluA"
  "4_ca_voter_fraud:N_Mua7Bodso"
  "5_trump_nbc:rykbcZkKTYs"
  "6_2020_footage:QDUaILS9FBo"
  "7_korea_garosero:VF9F3sxfdFQ"
  "8_spencer_pratt_la:DWFqD_xomb4"
  "9_cnn_election_fraud:BPTc-64keQo"
  "10_ga_audit:mwnvFPqkShk"
)

for item in "${VIDEOS[@]}"; do
    NAME="${item%%:*}"
    VID="${item##*:}"
    OUT="$SRC_DIR/$NAME.mp4"
    
    if [ -f "$OUT" ] && [ -s "$OUT" ]; then
        echo "[SKIP] $NAME ($VID) — already downloaded"
        continue
    fi
    
    echo "[DL] $NAME ($VID)..."
    yt-dlp \
        --extractor-args "youtube:player_client=android" \
        --retries 5 \
        --retry-sleep 10 \
        --socket-timeout 30 \
        --no-warnings \
        -f "worst[protocol=https]" \
        -o "$OUT" \
        "https://www.youtube.com/watch?v=$VID"
    
    if [ -f "$OUT" ] && [ -s "$OUT" ]; then
        SIZE=$(du -h "$OUT" | cut -f1)
        echo "[OK] $NAME ($SIZE)"
    else
        echo "[FAIL] $NAME"
    fi
    
    echo ""
done

echo "=== DOWNLOAD COMPLETE ==="
du -sh "$SRC_DIR"/
