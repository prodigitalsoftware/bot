from flask import Flask, request, jsonify, render_template_string
import requests
import re
import json

app = Flask(__name__)

# Embedded HTML/CSS/JS for the frontend
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Suno Music Downloader</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #121212;
            color: #e0e0e0;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
            padding: 20px;
            box-sizing: border-box;
        }
        .container {
            background-color: #1e1e1e;
            padding: 40px;
            border-radius: 12px;
            box-shadow: 0 8px 16px rgba(0,0,0,0.3);
            width: 100%;
            max-width: 500px;
            text-align: center;
        }
        h1 { color: #ffffff; margin-bottom: 10px; }
        p.subtitle { color: #a0a0a0; margin-bottom: 30px; font-size: 0.9em; }
        input[type="text"] {
            width: 100%;
            padding: 12px;
            margin-bottom: 15px;
            border: 1px solid #333;
            border-radius: 6px;
            background-color: #2a2a2a;
            color: #fff;
            font-size: 1em;
            box-sizing: border-box;
        }
        input[type="text"]:focus { outline: none; border-color: #8a2be2; }
        button {
            width: 100%;
            padding: 12px;
            background-color: #8a2be2;
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 1em;
            font-weight: bold;
            cursor: pointer;
            transition: background 0.2s;
        }
        button:hover { background-color: #7a1ed2; }
        button:disabled { background-color: #555; cursor: not-allowed; }
        .result {
            margin-top: 25px;
            padding: 15px;
            border-radius: 6px;
            display: none;
        }
        .success { background-color: #1b4332; border: 1px solid #2d6a4f; display: block; }
        .error { background-color: #4a1515; border: 1px solid #802020; display: block; color: #ffcccc; }
        .download-link {
            display: inline-block;
            margin-top: 10px;
            padding: 10px 20px;
            background-color: #2d6a4f;
            color: #fff;
            text-decoration: none;
            border-radius: 4px;
            font-weight: bold;
        }
        .download-link:hover { background-color: #40916c; }
        .loader {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #8a2be2;
            border-radius: 50%;
            width: 20px;
            height: 20px;
            animation: spin 1s linear infinite;
            display: inline-block;
            vertical-align: middle;
            margin-right: 10px;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎵 Suno Downloader</h1>
        <p class="subtitle">Paste a public Suno song URL to extract the direct audio download link.</p>
        
        <input type="text" id="urlInput" placeholder="https://suno.com/song/... or https://suno.com/@user/song/...">
        <button id="fetchBtn" onclick="getDownload()">Extract Download Link</button>
        
        <div id="result" class="result"></div>
    </div>

    <script>
        async function getDownload() {
            const url = document.getElementById('urlInput').value.trim();
            const btn = document.getElementById('fetchBtn');
            const resultDiv = document.getElementById('result');
            
            if (!url) {
                showError("Please paste a valid Suno URL.");
                return;
            }

            btn.disabled = true;
            btn.innerHTML = '<span class="loader"></span> Fetching...';
            resultDiv.className = 'result';
            resultDiv.style.display = 'none';

            try {
                const response = await fetch('/api/extract', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url: url })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    resultDiv.className = 'result success';
                    resultDiv.innerHTML = `
                        <p>✅ Audio URL found!</p>
                        <a href="${data.downloadUrl}" target="_blank" class="download-link">⬇️ Download Audio</a>
                        <p style="font-size: 0.8em; margin-top: 15px; color: #aaa;">
                            <i>Right-click the button above and select "Save link as..." if it opens in a new tab.</i>
                        </p>
                    `;
                } else {
                    showError(data.error || "Could not find the audio URL.");
                }
            } catch (err) {
                showError("Server error. Make sure the backend is running.");
            } finally {
                btn.disabled = false;
                btn.innerHTML = 'Extract Download Link';
            }
        }

        function showError(msg) {
            const resultDiv = document.getElementById('result');
            resultDiv.className = 'result error';
            resultDiv.innerHTML = `<p>❌ ${msg}</p>`;
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/extract', methods=['POST'])
def extract():
    data = request.json
    url = data.get('url', '')
    
    # Regex to extract the Song UUID from various Suno URL formats
    # Matches: suno.com/song/UUID or suno.com/@username/song/UUID
    match = re.search(r'suno\.com/(?:@[^/]+/)?song/([a-f0-9\-]{36})', url)
    
    if not match:
        # Fallback if they just pasted the raw UUID
        match = re.search(r'^([a-f0-9\-]{36})$', url)
        
    if not match:
        return jsonify({'success': False, 'error': 'Invalid URL. Please paste a valid Suno song link.'})
        
    song_id = match.group(1)
    page_url = f"https://suno.com/song/{song_id}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    try:
        # Fetch the public Suno page
        resp = requests.get(page_url, headers=headers, timeout=15)
        resp.raise_for_status()
        
        # Method 1: Look for the OpenGraph audio meta tag
        og_match = re.search(r'<meta property="og:audio" content="([^"]+)"', resp.text)
        if og_match:
            return jsonify({'success': True, 'downloadUrl': og_match.group(1)})
            
        # Method 2: Parse the embedded Next.js JSON data
        next_data_match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', resp.text)
        if next_data_match:
            json_data = json.loads(next_data_match.group(1))
            
            # Recursive search for the 'audio_url' key in the JSON
            def find_audio_url(obj):
                if isinstance(obj, dict):
                    if 'audio_url' in obj and obj['audio_url']:
                        return obj['audio_url']
                    for v in obj.values():
                        res = find_audio_url(v)
                        if res: return res
                elif isinstance(obj, list):
                    for item in obj:
                        res = find_audio_url(item)
                        if res: return res
                return None
            
            audio_url = find_audio_url(json_data)
            if audio_url:
                return jsonify({'success': True, 'downloadUrl': audio_url})

        return jsonify({'success': False, 'error': 'Audio URL not found in page metadata. The song might be private or deleted.'})

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 403:
            return jsonify({'success': False, 'error': 'Access Denied (403). Suno might be blocking automated requests. Try using a browser extension instead.'})
        return jsonify({'success': False, 'error': f'HTTP Error: {e}'})
    except Exception as e:
        return jsonify({'success': False, 'error': f'An error occurred: {str(e)}'})

if __name__ == '__main__':
    print("🚀 Suno Downloader is running at http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
