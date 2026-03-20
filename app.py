"""
Flask Video Reel Creator Application
A web application that stacks video clips vertically to create social media reels.
"""

import os
import json
import uuid
import threading
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory, current_app
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from vi import stack_videos
from config import get_config

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__, template_folder='.', static_folder='.')
config = get_config(os.getenv('FLASK_ENV', 'development'))
app.config.from_object(config)

# Enable CORS
CORS(app, resources={r"/*": {"origins": os.getenv('CORS_ORIGINS', '*')}})

# Create required directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Job storage (in-memory for development, would use database for production)
app.config['JOBS'] = {}

# Allowed video MIME types
ALLOWED_MIMES = {'video/mp4', 'video/mpeg', 'video/quicktime', 'video/x-msvideo', 'video/webm'}
ALLOWED_EXTENSIONS = {'.mp4', '.mpeg', '.mov', '.avi', '.mkv', '.webm'}


def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def get_job(job_id):
    """Get job from storage"""
    return app.config['JOBS'].get(job_id, {})


def update_job(job_id, **kwargs):
    """Update job status"""
    if job_id not in app.config['JOBS']:
        app.config['JOBS'][job_id] = {
            'job_id': job_id,
            'created_at': datetime.now().isoformat(),
            'status': 'queued',
            'progress': 0,
            'message': 'Job queued'
        }
    app.config['JOBS'][job_id].update(kwargs)


def progress_callback(job_id):
    """Create a progress callback function for video processing"""
    def callback(progress, message):
        update_job(job_id, progress=progress, message=message)
        print(f"Job {job_id}: {progress}% - {message}")
    return callback


def process_video_thread(job_id, meme_path, gameplay_path, output_path, caption=''):
    """Process video in background thread"""
    try:
        update_job(job_id, status='processing', progress=5, message='Starting video processing')
        
        # Call video processing function with progress callback
        result = stack_videos(
            meme_path,
            gameplay_path,
            output_path,
            caption=caption,
            progress_callback=progress_callback(job_id)
        )
        
        # Get output filename for preview/download URLs
        output_filename = os.path.basename(result)
        
        update_job(
            job_id,
            status='done',
            progress=100,
            message='Video processing complete',
            preview_url=f'/preview/{output_filename}',
            download_url=f'/download/{output_filename}',
            output_file=output_filename
        )
        
        print(f"✅ Job {job_id} completed: {result}")
        
    except Exception as e:
        error_msg = str(e)
        update_job(
            job_id,
            status='error',
            progress=0,
            message=f'Error: {error_msg}',
            error=error_msg
        )
        print(f"❌ Job {job_id} failed: {error_msg}")


@app.route('/')
def index():
    """Serve the HTML upload form and dashboard"""
    # Return a basic HTML interface if no template is provided
    html = '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Video Reel Creator</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }
            .container {
                background: white;
                border-radius: 10px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                padding: 40px;
                max-width: 600px;
                width: 100%;
            }
            h1 {
                color: #333;
                margin-bottom: 10px;
                font-size: 28px;
            }
            .subtitle {
                color: #666;
                margin-bottom: 30px;
                font-size: 14px;
            }
            .form-group {
                margin-bottom: 20px;
            }
            label {
                display: block;
                color: #333;
                font-weight: 600;
                margin-bottom: 8px;
                font-size: 14px;
            }
            input[type="file"],
            input[type="text"],
            textarea {
                width: 100%;
                padding: 12px;
                border: 2px solid #e0e0e0;
                border-radius: 5px;
                font-family: inherit;
                font-size: 14px;
            }
            input[type="file"]:focus,
            input[type="text"]:focus,
            textarea:focus {
                outline: none;
                border-color: #667eea;
                box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
            }
            textarea {
                resize: vertical;
                min-height: 80px;
            }
            button {
                width: 100%;
                padding: 12px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: 600;
                font-size: 16px;
                cursor: pointer;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            button:hover:not(:disabled) {
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3);
            }
            button:disabled {
                opacity: 0.6;
                cursor: not-allowed;
            }
            #progress-section {
                display: none;
                margin-top: 30px;
                padding-top: 30px;
                border-top: 2px solid #e0e0e0;
            }
            .progress-bar {
                width: 100%;
                height: 8px;
                background: #e0e0e0;
                border-radius: 4px;
                overflow: hidden;
                margin-bottom: 10px;
            }
            .progress-fill {
                height: 100%;
                background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
                width: 0%;
                transition: width 0.3s ease;
            }
            .progress-text {
                color: #666;
                font-size: 13px;
                margin-bottom: 15px;
            }
            #video-preview {
                display: none;
                margin-top: 20px;
                border-radius: 5px;
                overflow: hidden;
            }
            #video-preview video {
                width: 100%;
                background: #000;
            }
            .download-btn {
                display: none;
                margin-top: 15px;
            }
            .download-btn a {
                display: inline-block;
                padding: 12px 30px;
                background: #4caf50;
                color: white;
                text-decoration: none;
                border-radius: 5px;
                font-weight: 600;
                transition: background 0.2s;
            }
            .download-btn a:hover {
                background: #45a049;
            }
            .error {
                color: #d32f2f;
                font-size: 13px;
                margin-top: 5px;
                display: none;
            }
            .success {
                color: #388e3c;
                font-size: 13px;
                margin-top: 5px;
                display: none;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎬 Video Reel Creator</h1>
            <p class="subtitle">Stack videos vertically for TikTok, Reels & YouTube Shorts (1080×1920)</p>
            
            <form id="upload-form">
                <div class="form-group">
                    <label for="meme">Meme/Content Video (Top) *</label>
                    <input type="file" id="meme" name="meme_video" accept="video/*" required>
                    <div class="error" id="meme-error"></div>
                </div>

                <div class="form-group">
                    <label for="gameplay">Gameplay Video (Bottom) *</label>
                    <input type="file" id="gameplay" name="gameplay_video" accept="video/*" required>
                    <div class="error" id="gameplay-error"></div>
                </div>

                <div class="form-group">
                    <label for="caption">Caption (Optional)</label>
                    <textarea id="caption" name="caption" placeholder="Add a caption to overlay on the video..."></textarea>
                </div>

                <button type="submit" id="submit-btn">Process Video</button>
            </form>

            <div id="progress-section">
                <div class="progress-bar">
                    <div class="progress-fill" id="progress-fill"></div>
                </div>
                <div class="progress-text">
                    <span id="progress-percent">0</span>% - <span id="progress-message">Starting...</span>
                </div>
                
                <div id="video-preview">
                    <video controls></video>
                </div>
                
                <div class="download-btn" id="download-section">
                    <a id="download-link" href="#" download>⬇️ Download Video</a>
                </div>
            </div>
        </div>

        <script>
            const form = document.getElementById('upload-form');
            const submitBtn = document.getElementById('submit-btn');
            const progressSection = document.getElementById('progress-section');
            const progressFill = document.getElementById('progress-fill');
            const progressPercent = document.getElementById('progress-percent');
            const progressMessage = document.getElementById('progress-message');
            const videoPreview = document.getElementById('video-preview');
            const downloadSection = document.getElementById('download-section');
            const downloadLink = document.getElementById('download-link');

            form.addEventListener('submit', async (e) => {
                e.preventDefault();

                const formData = new FormData(form);
                const memeFile = document.getElementById('meme').files[0];
                const gameplayFile = document.getElementById('gameplay').files[0];

                // Validation
                if (!memeFile) {
                    document.getElementById('meme-error').textContent = 'Please select a meme video';
                    document.getElementById('meme-error').style.display = 'block';
                    return;
                }
                if (!gameplayFile) {
                    document.getElementById('gameplay-error').textContent = 'Please select a gameplay video';
                    document.getElementById('gameplay-error').style.display = 'block';
                    return;
                }

                // Hide errors
                document.getElementById('meme-error').style.display = 'none';
                document.getElementById('gameplay-error').style.display = 'none';

                // Show progress section
                submitBtn.disabled = true;
                progressSection.style.display = 'block';
                videoPreview.style.display = 'none';
                downloadSection.style.display = 'none';

                try {
                    // Submit form
                    const response = await fetch('/process', {
                        method: 'POST',
                        body: formData
                    });

                    if (!response.ok) {
                        throw new Error(`HTTP ${response.status}`);
                    }

                    const data = await response.json();
                    const jobId = data.job_id;

                    // Poll for status
                    const pollStatus = async () => {
                        const statusResponse = await fetch(`/status/${jobId}`);
                        const status = await statusResponse.json();

                        progressFill.style.width = status.progress + '%';
                        progressPercent.textContent = status.progress;
                        progressMessage.textContent = status.message;

                        if (status.status === 'done') {
                            videoPreview.querySelector('video').src = status.preview_url;
                            videoPreview.style.display = 'block';
                            downloadLink.href = status.download_url;
                            downloadSection.style.display = 'block';
                            submitBtn.disabled = false;
                        } else if (status.status === 'error') {
                            alert('Error: ' + status.error);
                            submitBtn.disabled = false;
                        } else {
                            setTimeout(pollStatus, 500);
                        }
                    };

                    pollStatus();
                } catch (error) {
                    alert('Error: ' + error.message);
                    submitBtn.disabled = false;
                    progressSection.style.display = 'none';
                }
            });
        </script>
    </body>
    </html>
    '''
    return html


@app.route('/process', methods=['POST'])
def process():
    """Upload videos and start processing"""
    # Validate files are present
    if 'meme_video' not in request.files or 'gameplay_video' not in request.files:
        return jsonify({'success': False, 'error': 'Missing video files'}), 400

    meme_file = request.files['meme_video']
    gameplay_file = request.files['gameplay_video']
    caption = request.form.get('caption', '')

    if meme_file.filename == '' or gameplay_file.filename == '':
        return jsonify({'success': False, 'error': 'No selected files'}), 400

    if not (allowed_file(meme_file.filename) and allowed_file(gameplay_file.filename)):
        return jsonify({'success': False, 'error': 'Invalid file type'}), 400

    # Save uploaded files
    meme_filename = secure_filename(f"meme_{uuid.uuid4()}_{meme_file.filename}")
    gameplay_filename = secure_filename(f"gameplay_{uuid.uuid4()}_{gameplay_file.filename}")
    
    meme_path = os.path.join(app.config['UPLOAD_FOLDER'], meme_filename)
    gameplay_path = os.path.join(app.config['UPLOAD_FOLDER'], gameplay_filename)
    
    meme_file.save(meme_path)
    gameplay_file.save(gameplay_path)

    # Create job
    job_id = str(uuid.uuid4())
    output_filename = f"output_{job_id}.mp4"
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

    update_job(job_id, status='queued', progress=0, message='Video queued for processing')

    # Start background thread for processing
    thread = threading.Thread(
        target=process_video_thread,
        args=(job_id, meme_path, gameplay_path, output_path, caption),
        daemon=True
    )
    thread.start()

    return jsonify({'success': True, 'job_id': job_id}), 202


@app.route('/status/<job_id>', methods=['GET'])
def status(job_id):
    """Poll the status of a processing job"""
    job = get_job(job_id)
    
    if not job:
        return jsonify({'status': 'not_found', 'error': 'Job not found'}), 404

    return jsonify(job), 200


@app.route('/preview/<filename>', methods=['GET'])
def preview(filename):
    """Stream video for browser preview"""
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], secure_filename(filename))
    
    if not os.path.exists(output_path):
        return jsonify({'error': 'File not found'}), 404

    return send_file(output_path, mimetype='video/mp4')


@app.route('/download/<filename>', methods=['GET'])
def download(filename):
    """Download processed video as attachment"""
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], secure_filename(filename))
    
    if not os.path.exists(output_path):
        return jsonify({'error': 'File not found'}), 404

    return send_file(
        output_path,
        mimetype='video/mp4',
        as_attachment=True,
        download_name=filename
    )


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'environment': app.config.get('ENV', 'unknown'),
        'timestamp': datetime.now().isoformat()
    }), 200


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error"""
    return jsonify({
        'success': False,
        'error': 'File too large (max 500MB per file)'
    }), 413


@app.errorhandler(500)
def internal_error(error):
    """Handle internal server error"""
    print(f"Internal error: {error}")
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


if __name__ == '__main__':
    # Development server
    debug = app.config.get('DEBUG', False)
    port = int(os.getenv('PORT', 5000))
    
    print(f"""
    ╔════════════════════════════════════════╗
    ║     🎬 Video Reel Creator              ║
    ║                                        ║
    ║  Environment: {app.config.get('ENV', 'unknown').ljust(20)} ║
    ║  Debug: {str(debug).ljust(28)} ║
    ║  URL: http://localhost:{port}          ║
    ║                                        ║
    ║  Press Ctrl+C to stop the server       ║
    ╚════════════════════════════════════════╝
    """)
    
    app.run(host='0.0.0.0', port=port, debug=debug)
