from flask import Flask, request, jsonify, render_template_string
import cloudscraper
import re
import json
import os

app = Flask(__name__)

# Create a cloudscraper session to bypass basic Cloudflare protections
scraper = cloudscraper.create_scraper()

# [ ... KEEP THE EXACT SAME HTML_TEMPLATE STRING FROM THE PREVIOUS CODE ... ]
# (Copy the entire HTML_TEMPLATE = """ ... """ block from the previous response and paste it here)

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/extract', methods=['POST'])
def extract():
    data = request.json
    url = data.get('url', '')
    
    match = re.search(r'suno\.com/(?:@[^/]+/)?song/([a-f0-9\-]{36})', url)
    if not match:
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
        # Use cloudscraper instead of standard requests
        resp = scraper.get(page_url, headers=headers, timeout=15)
        resp.raise_for_status()
        
        og_match = re.search(r'<meta property="og:audio" content="([^"]+)"', resp.text)
        if og_match:
            return jsonify({'success': True, 'downloadUrl': og_match.group(1)})
            
        next_data_match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', resp.text)
        if next_data_match:
            json_data = json.loads(next_data_match.group(1))
            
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

        return jsonify({'success': False, 'error': 'Audio URL not found. The song might be private, deleted, or heavily protected.'})

    except Exception as e:
        return jsonify({'success': False, 'error': f'An error occurred: {str(e)}'})

if __name__ == '__main__':
    # Render provides the PORT environment variable. Default to 5000 for local testing.
    port = int(os.environ.get("PORT", 5000))
    # Run on 0.0.0.0 to make it accessible externally
    app.run(host="0.0.0.0", port=port, debug=False)
