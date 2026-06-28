import os
import uuid
import random
import subprocess
import math
import base64
from flask import Flask, request, jsonify, send_file, Response
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024
UPLOAD_FOLDER = '/tmp/splitz_uploads'
OUTPUT_FOLDER = '/tmp/splitz_outputs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Embed logo as base64
LOGO_PATH = os.path.join(os.path.dirname(__file__), 'logo.png')
LOGO_B64 = ""
if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, 'rb') as f:
        LOGO_B64 = base64.b64encode(f.read()).decode()

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Splitz</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root { --purple: #7c3aed; --cyan: #22d3ee; --grad: linear-gradient(135deg, #7c3aed, #22d3ee); --grad-btn: linear-gradient(135deg, #7c3aed, #0ea5e9); }
  body { background: #0a0a0a; color: #f0f0f0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; min-height: 100vh; padding: 24px 20px 48px; }
  header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 32px; }
  .logo { height: 52px; width: auto; }
  .badge { background: #1a1a1a; border: 1px solid #2a2a2a; border-radius: 20px; padding: 4px 12px; font-size: 11px; color: #888; letter-spacing: 0.5px; text-transform: uppercase; }
  .card { background: #111; border: 1px solid #1f1f1f; border-radius: 16px; padding: 20px; margin-bottom: 16px; }
  .card-label { font-size: 11px; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; color: #666; margin-bottom: 14px; }
  .upload-zone { border: 2px dashed #2a2a2a; border-radius: 12px; padding: 36px 20px; text-align: center; cursor: pointer; transition: border-color 0.2s, background 0.2s; position: relative; }
  .upload-zone:hover, .upload-zone.drag { border-color: #22d3ee; background: #22d3ee10; }
  .upload-zone input { position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; height: 100%; }
  .upload-icon { width: 48px; height: 48px; background: #1a1a1a; border-radius: 12px; display: flex; align-items: center; justify-content: center; margin: 0 auto 12px; font-size: 22px; }
  .upload-title { font-size: 16px; font-weight: 600; margin-bottom: 4px; }
  .upload-sub { font-size: 13px; color: #555; }
  .file-selected { display: none; align-items: center; gap: 12px; padding: 12px; background: #1a1a1a; border-radius: 10px; margin-top: 12px; }
  .file-selected.show { display: flex; }
  .file-icon { font-size: 24px; }
  .file-info { flex: 1; min-width: 0; }
  .file-name { font-size: 13px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .file-size { font-size: 11px; color: #666; margin-top: 2px; }
  .file-remove { background: none; border: none; color: #666; cursor: pointer; font-size: 18px; padding: 4px; }
  .slider-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
  .slider-title { font-size: 15px; font-weight: 600; }
  .slider-value { background: var(--grad-btn); color: #fff; border-radius: 8px; padding: 4px 10px; font-size: 14px; font-weight: 700; min-width: 52px; text-align: center; }
  .slider-desc { font-size: 12px; color: #555; margin-bottom: 14px; }
  input[type=range] { -webkit-appearance: none; width: 100%; height: 4px; background: #2a2a2a; border-radius: 4px; outline: none; cursor: pointer; }
  input[type=range]::-webkit-slider-thumb { -webkit-appearance: none; width: 22px; height: 22px; background: linear-gradient(135deg, #7c3aed, #22d3ee); border-radius: 50%; border: 3px solid #0a0a0a; }
  .slider-limits { display: flex; justify-content: space-between; font-size: 11px; color: #444; margin-top: 8px; }
  .stats-row { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
  .stat { background: #1a1a1a; border-radius: 10px; padding: 12px; text-align: center; }
  .stat-label { font-size: 10px; color: #555; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px; }
  .stat-value { font-size: 18px; font-weight: 700; background: var(--grad); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
  .btn-process { width: 100%; padding: 18px; background: var(--grad-btn); border: none; border-radius: 14px; color: #fff; font-size: 17px; font-weight: 700; cursor: pointer; transition: opacity 0.2s, transform 0.1s; margin-top: 8px; }
  .btn-process:active { transform: scale(0.98); }
  .btn-process:disabled { opacity: 0.4; cursor: not-allowed; }
  .progress-card { display: none; }
  .progress-card.show { display: block; }
  .progress-status { font-size: 14px; color: #888; margin-bottom: 14px; }
  .progress-bar-bg { background: #1f1f1f; border-radius: 8px; height: 8px; overflow: hidden; }
  .progress-bar-fill { height: 100%; background: linear-gradient(90deg, #7c3aed, #22d3ee); border-radius: 8px; width: 0%; transition: width 0.4s ease; }
  .progress-steps { display: flex; justify-content: space-between; margin-top: 10px; font-size: 11px; color: #444; }
  .progress-steps span.active { color: #22d3ee; }
  .download-card { display: none; }
  .download-card.show { display: block; }
  .btn-download { width: 100%; padding: 18px; background: #1a2e1a; border: 1px solid #2d5a2d; border-radius: 14px; color: #4ade80; font-size: 17px; font-weight: 700; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 10px; text-decoration: none; }
  .btn-again { width: 100%; padding: 14px; background: none; border: 1px solid #2a2a2a; border-radius: 14px; color: #888; font-size: 15px; cursor: pointer; margin-top: 10px; }
  .error-msg { background: #2a1010; border: 1px solid #5a2020; border-radius: 10px; padding: 14px; color: #f87171; font-size: 13px; margin-top: 12px; display: none; }
  .error-msg.show { display: block; }
</style>
</head>
<body>
<header>
  <img src="/logo" alt="Splitz" class="logo">
  <div class="badge">by Empire</div>
</header>
<div class="card" id="uploadCard">
  <div class="card-label">Video File</div>
  <div class="upload-zone" id="uploadZone">
    <input type="file" id="fileInput" accept="video/*">
    <div class="upload-icon">🎬</div>
    <div class="upload-title">Tap to upload video</div>
    <div class="upload-sub">MP4, MOV, AVI — up to 500MB</div>
  </div>
  <div class="file-selected" id="fileSelected">
    <div class="file-icon">🎥</div>
    <div class="file-info">
      <div class="file-name" id="fileName">—</div>
      <div class="file-size" id="fileSize">—</div>
    </div>
    <button class="file-remove" id="fileRemove">✕</button>
  </div>
</div>
<div class="card">
  <div class="card-label">Clip Length</div>
  <div class="slider-row">
    <div class="slider-title">Each clip duration</div>
    <div class="slider-value" id="clipVal">3s</div>
  </div>
  <div class="slider-desc">Shorter = more chaotic · Longer = more cinematic</div>
  <input type="range" id="clipSlider" min="2" max="30" value="3" step="1">
  <div class="slider-limits"><span>2s</span><span>30s</span></div>
</div>
<div class="card">
  <div class="card-label">Output Duration</div>
  <div class="slider-row">
    <div class="slider-title">Final video length</div>
    <div class="slider-value" id="durationVal">5:00</div>
  </div>
  <div class="slider-desc">Set how long the final shuffled video will be</div>
  <input type="range" id="durationSlider" min="4" max="10" value="5" step="0.5">
  <div class="slider-limits"><span>4 min</span><span>10 min</span></div>
</div>
<div class="card">
  <div class="card-label">Preview</div>
  <div class="stats-row">
    <div class="stat"><div class="stat-label">Output</div><div class="stat-value" id="statDuration">5:00</div></div>
    <div class="stat"><div class="stat-label">Clip Size</div><div class="stat-value" id="statClip">3s</div></div>
    <div class="stat"><div class="stat-label">Est. Clips</div><div class="stat-value" id="statClips">100</div></div>
  </div>
</div>
<button class="btn-process" id="processBtn" disabled>Upload a video to continue</button>
<div class="error-msg" id="errorMsg"></div>
<div class="card progress-card" id="progressCard">
  <div class="card-label">Processing</div>
  <div class="progress-status" id="progressStatus">Starting...</div>
  <div class="progress-bar-bg"><div class="progress-bar-fill" id="progressFill"></div></div>
  <div class="progress-steps">
    <span id="step1">Cutting</span><span id="step2">Shuffling</span><span id="step3">Stitching</span><span id="step4">Done</span>
  </div>
</div>
<div class="card download-card" id="downloadCard">
  <div class="card-label">Ready</div>
  <a class="btn-download" id="downloadBtn" href="#" download>⬇️ Download Video</a>
  <button class="btn-again" id="againBtn">← Process another video</button>
</div>
<script>
  let selectedFile = null;
  const fileInput = document.getElementById('fileInput');
  const fileSelected = document.getElementById('fileSelected');
  const fileName = document.getElementById('fileName');
  const fileSize = document.getElementById('fileSize');
  const processBtn = document.getElementById('processBtn');
  const clipSlider = document.getElementById('clipSlider');
  const durationSlider = document.getElementById('durationSlider');
  const errorMsg = document.getElementById('errorMsg');

  function formatDuration(mins) {
    const m = Math.floor(mins);
    const s = Math.round((mins - m) * 60);
    return m + ':' + s.toString().padStart(2,'0');
  }

  function updateStats() {
    const clip = parseInt(clipSlider.value);
    const dur = parseFloat(durationSlider.value);
    const clips = Math.ceil((dur * 60) / clip);
    document.getElementById('clipVal').textContent = clip + 's';
    document.getElementById('durationVal').textContent = formatDuration(dur);
    document.getElementById('statDuration').textContent = formatDuration(dur);
    document.getElementById('statClip').textContent = clip + 's';
    document.getElementById('statClips').textContent = clips;
  }

  clipSlider.addEventListener('input', updateStats);
  durationSlider.addEventListener('input', updateStats);
  updateStats();

  fileInput.addEventListener('change', (e) => {
    const f = e.target.files[0];
    if (!f) return;
    selectedFile = f;
    fileName.textContent = f.name;
    fileSize.textContent = (f.size / (1024*1024)).toFixed(1) + ' MB';
    fileSelected.classList.add('show');
    processBtn.disabled = false;
    processBtn.textContent = 'Chop & Shuffle';
    errorMsg.classList.remove('show');
  });

  document.getElementById('fileRemove').addEventListener('click', () => {
    selectedFile = null;
    fileInput.value = '';
    fileSelected.classList.remove('show');
    processBtn.disabled = true;
    processBtn.textContent = 'Upload a video to continue';
  });

  function setProgress(pct, status, activeStep) {
    document.getElementById('progressFill').style.width = pct + '%';
    document.getElementById('progressStatus').textContent = status;
    ['step1','step2','step3','step4'].forEach((s,i) => {
      document.getElementById(s).classList.toggle('active', i === activeStep);
    });
  }

  processBtn.addEventListener('click', async () => {
    if (!selectedFile) return;
    document.getElementById('progressCard').classList.add('show');
    document.getElementById('downloadCard').classList.remove('show');
    errorMsg.classList.remove('show');
    processBtn.disabled = true;
    processBtn.textContent = 'Processing...';
    setProgress(10, 'Uploading video...', 0);
    const formData = new FormData();
    formData.append('video', selectedFile);
    formData.append('clip_length', clipSlider.value);
    formData.append('output_duration', parseFloat(durationSlider.value) * 60);
    let prog = 10;
    const ticker = setInterval(() => {
      if (prog < 85) {
        prog += Math.random() * 3;
        const step = prog < 35 ? 0 : prog < 65 ? 1 : 2;
        const statuses = ['Cutting clips...', 'Shuffling clips...', 'Stitching video...'];
        setProgress(Math.min(prog, 85), statuses[step], step);
      }
    }, 800);
    try {
      const res = await fetch('/process', { method: 'POST', body: formData });
      const data = await res.json();
      clearInterval(ticker);
      if (!res.ok || data.error) throw new Error(data.error || 'Processing failed');
      setProgress(100, 'Done!', 3);
      setTimeout(() => {
        document.getElementById('progressCard').classList.remove('show');
        document.getElementById('downloadCard').classList.add('show');
        document.getElementById('downloadBtn').href = '/download/' + data.job_id;
        processBtn.textContent = 'Chop & Shuffle';
        processBtn.disabled = false;
      }, 800);
    } catch (err) {
      clearInterval(ticker);
      document.getElementById('progressCard').classList.remove('show');
      errorMsg.textContent = '❌ ' + err.message;
      errorMsg.classList.add('show');
      processBtn.disabled = false;
      processBtn.textContent = 'Chop & Shuffle';
    }
  });

  document.getElementById('againBtn').addEventListener('click', () => {
    document.getElementById('downloadCard').classList.remove('show');
    selectedFile = null;
    fileInput.value = '';
    fileSelected.classList.remove('show');
    processBtn.disabled = true;
    processBtn.textContent = 'Upload a video to continue';
  });
</script>
</body>
</html>"""


def get_video_duration(path):
    result = subprocess.run([
        'ffprobe', '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        path
    ], capture_output=True, text=True)
    return float(result.stdout.strip())


def cut_and_shuffle(input_path, clip_length, output_duration, job_id):
    duration = get_video_duration(input_path)
    clips_dir = os.path.join(UPLOAD_FOLDER, job_id)
    os.makedirs(clips_dir, exist_ok=True)
    num_source_clips = math.floor(duration / clip_length)
    if num_source_clips < 1:
        raise ValueError("Video too short for selected clip length")
    clips_needed = math.ceil(output_duration / clip_length)
    clip_paths = []
    for i in range(num_source_clips):
        start = i * clip_length
        clip_path = os.path.join(clips_dir, f'clip_{i:04d}.mp4')
        subprocess.run([
            'ffmpeg', '-y', '-ss', str(start), '-i', input_path,
            '-t', str(clip_length), '-an', '-c:v', 'libx264',
            '-preset', 'ultrafast', '-crf', '23',
            '-avoid_negative_ts', 'make_zero', clip_path
        ], capture_output=True)
        if os.path.exists(clip_path):
            clip_paths.append(clip_path)
    if not clip_paths:
        raise ValueError("No clips were generated")
    random.shuffle(clip_paths)
    selected = []
    while len(selected) < clips_needed:
        pool = clip_paths.copy()
        random.shuffle(pool)
        selected.extend(pool)
    selected = selected[:clips_needed]
    concat_file = os.path.join(clips_dir, 'concat.txt')
    with open(concat_file, 'w') as f:
        for p in selected:
            f.write(f"file '{p}'\n")
    output_path = os.path.join(OUTPUT_FOLDER, f'{job_id}_output.mp4')
    subprocess.run([
        'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
        '-i', concat_file, '-c:v', 'libx264', '-preset', 'ultrafast',
        '-crf', '23', '-an', output_path
    ], capture_output=True)
    import shutil
    shutil.rmtree(clips_dir, ignore_errors=True)
    return output_path


@app.route('/')
def index():
    return Response(HTML, mimetype='text/html')


@app.route('/logo')
def logo():
    if LOGO_B64:
        img_data = base64.b64decode(LOGO_B64)
        return Response(img_data, mimetype='image/png')
    return '', 404


@app.route('/process', methods=['POST'])
def process():
    if 'video' not in request.files:
        return jsonify({'error': 'No video uploaded'}), 400
    file = request.files['video']
    clip_length = float(request.form.get('clip_length', 3))
    output_duration = float(request.form.get('output_duration', 300))
    if clip_length < 2:
        return jsonify({'error': 'Clip length must be at least 2 seconds'}), 400
    if output_duration < 240 or output_duration > 600:
        return jsonify({'error': 'Output duration must be between 4 and 10 minutes'}), 400
    job_id = str(uuid.uuid4())
    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, f'{job_id}_{filename}')
    file.save(input_path)
    try:
        output_path = cut_and_shuffle(input_path, clip_length, output_duration, job_id)
        os.remove(input_path)
        return jsonify({'job_id': job_id})
    except Exception as e:
        if os.path.exists(input_path):
            os.remove(input_path)
        return jsonify({'error': str(e)}), 500


@app.route('/download/<job_id>')
def download(job_id):
    job_id = job_id.replace('..', '').replace('/', '')
    output_path = os.path.join(OUTPUT_FOLDER, f'{job_id}_output.mp4')
    if not os.path.exists(output_path):
        return jsonify({'error': 'File not found'}), 404
    return send_file(output_path, as_attachment=True, download_name='splitz_output.mp4')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
