
set -e

echo "==> Checking Python..."
python3 --version

echo "==> Installing Python dependencies..."
pip install -r requirements.txt

echo "==> Downloading Whisper base model (first run only)..."
python3 -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"

echo "==> Checking claude-code CLI..."
if ! command -v claude &> /dev/null; then
    echo "⚠️  'claude' CLI not found. Install it with:"
    echo "    npm install -g @anthropic-ai/claude-code"
    echo "    Then run: claude --auth"
else
    echo "✅ claude CLI found: $(which claude)"
fi

echo ""
echo "✅ Setup complete! Run with:"
echo "   python3 main.py          # press-to-speak mode"
echo "   python3 main.py --auto   # fully hands-free mode"