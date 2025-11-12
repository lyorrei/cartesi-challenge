#!/bin/bash
cd /Users/lyo.quintao/development/rollups-workshop/rollups/challenge
echo "🔨 Rebuilding Cartesi application..."
cartesi build
echo "✅ Build complete!"
echo "🚀 Starting Cartesi..."
cartesi run --block-time 1 --epoch-length 10
