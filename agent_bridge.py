import urllib.request, json, sys, os, re, time

GEMINI_API_KEY = "YOUR_API_KEY_HERE"  # <-- REPLACE WITH YOUR GEMINI API KEY

SYSTEM_PROMPT = """You are a coding agent. When asked to build something, you MUST output the complete file contents inside markdown code blocks with the language specified, like:

```html
<your html here>
```

```css
<your css here>
```

Always output complete, working code. Never truncate. Always include all files needed."""

def extract_and_create_files(reply: str, base_dir: str = "."):
    created = False

    # Method 1: <create_file path="..."> tags
    pattern = r'<create_file path="([^"]+)">(.*?)</create_file>'
    matches = re.findall(pattern, reply, re.DOTALL)
    for filepath, content in matches:
        full_path = os.path.join(base_dir, filepath)
        os.makedirs(os.path.dirname(full_path) or ".", exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content.strip())
        print(f"   Created: {full_path}")
        created = True

   
    if not created:
        ext_map = {
            "html": "index.html", "css": "style.css", "js": "script.js",
            "python": "main.py", "py": "main.py", "json": "data.json",
            "ts": "index.ts", "jsx": "index.jsx", "tsx": "index.tsx"
        }
        block_pattern = r'```(\w+)\n(.*?)```'
        blocks = re.findall(block_pattern, reply, re.DOTALL)
        used_names = {}
        for lang, content in blocks:
            lang = lang.lower()
            if lang in ext_map:
                base_name = ext_map[lang]
                count = used_names.get(base_name, 0)
                used_names[base_name] = count + 1
                if count > 0:
                    name, ext = os.path.splitext(base_name)
                    base_name = f"{name}_{count}{ext}"
                full_path = os.path.join(base_dir, base_name)
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(content.strip())
                print(f"   Created: {full_path}")
                created = True

    return created

class AgentBridge:
    def __init__(self):
        self.ready = True
        self.history = []

    def start(self):
        print(" Voice-Gemini ready! Files will be created automatically.\n")

    def send(self, text: str):
        print(f"\n🤖 Sending: {text}\n")

        self.history.append({"role": "user", "parts": [{"text": text}]})

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={GEMINI_API_KEY}"
        body = json.dumps({
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": self.history
        }).encode()

        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})

        for attempt in range(3):
            try:
                with urllib.request.urlopen(req) as resp:
                    data = json.loads(resp.read())
                    reply = data["candidates"][0]["content"]["parts"][0]["text"]

                    self.history.append({"role": "model", "parts": [{"text": reply}]})

                    files_created = extract_and_create_files(reply)

                    clean = re.sub(r'<create_file[^>]+>.*?</create_file>', '', reply, flags=re.DOTALL)
                    clean = re.sub(r'```\w*\n.*?```', '', clean, flags=re.DOTALL).strip()
                    if clean:
                        print(clean)
                    if files_created:
                        print("\n📁 Files created in your Voice folder!")
                    else:
                        print("\n⚠️  No files were created (Gemini gave no code blocks)")
                    return

            except Exception as e:
                if "429" in str(e) and attempt < 2:
                    print(f" Rate limited, retrying in 15s...")
                    time.sleep(15)
                else:
                    print(f" Error: {e}")
                    return

    def is_alive(self): return self.ready
    def wait(self): pass