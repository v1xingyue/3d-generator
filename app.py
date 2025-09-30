#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask Web Application for Image to 3D STL Generation
Provides a web interface for the 3D generation workflow
"""

import os
import time
import uuid
import threading
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename
from workflow import ImageTo3DWorkflow
from prompt import Q_STYLE_DECORATION, REALISTIC_STYLE_DECORATION, get_main_prompt
from models import db_manager
from config import config_manager, get_config_value

# Initialize Flask app
app = Flask(__name__)

# Load configuration
app.secret_key = get_config_value('app.secret_key', 'your-secret-key-here')
app.config['MAX_CONTENT_LENGTH'] = get_config_value('app.max_content_length', 16 * 1024 * 1024)

# Database configuration
db_type = get_config_value('database.type', 'mysql')
if db_type == 'mysql':
    db_host = get_config_value('database.host', 'localhost')
    db_port = get_config_value('database.port', 3306)
    db_username = get_config_value('database.username', 'hunyuan3d')
    db_password = get_config_value('database.password', '')
    db_name = get_config_value('database.database', 'hunyuan3d')
    db_charset = get_config_value('database.charset', 'utf8mb4')
    
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}?charset={db_charset}'
elif db_type == 'sqlite':
    db_path = get_config_value('database.path', 'app_data.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
elif db_type == 'postgresql':
    db_host = get_config_value('database.host', 'localhost')
    db_port = get_config_value('database.port', 5432)
    db_username = get_config_value('database.username', 'hunyuan3d')
    db_password = get_config_value('database.password', '')
    db_name = get_config_value('database.database', 'hunyuan3d')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{db_username}:{db_password}@{db_host}:{db_port}/{db_name}'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db_manager.init_app(app)

# Configuration from YAML
UPLOAD_FOLDER = get_config_value('app.upload_folder', 'uploads')
ALLOWED_EXTENSIONS = set(get_config_value('app.allowed_extensions', ['png', 'jpg', 'jpeg', 'gif', 'bmp']))

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('static', exist_ok=True)
os.makedirs('templates', exist_ok=True)

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """First page: Upload image and configure prompts"""
    # 传递prompt.py中的变量给模板
    template_vars = {
        'page_title': '国庆主题3D手办生成器',
        'page_description': '上传图片，生成精美的国庆主题3D手办模型',
        'q_style_decoration': Q_STYLE_DECORATION,
        'realistic_style_decoration': REALISTIC_STYLE_DECORATION,
        'main_prompt_template': get_main_prompt('{style_decoration}'),
        'submit_button_text': '开始生成国庆主题3D手办'
    }
    return render_template('index.html', **template_vars)

@app.route('/history')
def history():
    """History page: Show all previous sessions"""
    history_list = db_manager.get_history_list()
    return render_template('history.html', history_list=history_list)

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and start workflow"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Save uploaded file
        filename = secure_filename(file.filename)
        timestamp = int(time.time())
        unique_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)
        
        # Get prompt configurations from form
        prompt_config = {
            'q_style_decoration': request.form.get('q_style_decoration', Q_STYLE_DECORATION),
            'realistic_style_decoration': request.form.get('realistic_style_decoration', REALISTIC_STYLE_DECORATION),
            'main_prompt_template': request.form.get('main_prompt_template', ''),
            'selected_style': request.form.get('style', 'q_style')
        }
        
        # Generate session ID
        session_id = str(uuid.uuid4())[:8]
        session['session_id'] = session_id
        session['file_path'] = file_path
        session['prompt_config'] = prompt_config
        
        # Initialize job status in database
        db_manager.create_job_status(
            session_id=session_id,
            status='starting',
            progress=0,
            message='Initializing workflow...'
        )
        
        # Add to history in database
        db_manager.add_history_item(
            session_id=session_id,
            filename=filename,
            upload_time=time.strftime('%Y-%m-%d %H:%M:%S'),
            status='starting',
            style=prompt_config['selected_style']
        )
        
        # Start workflow in background thread
        thread = threading.Thread(target=run_workflow, args=(session_id, file_path, prompt_config))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'redirect_url': url_for('progress', session_id=session_id)
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/progress')
@app.route('/progress/<session_id>')
def progress(session_id=None):
    """Second page: Show generation progress"""
    if not session_id:
        session_id = session.get('session_id')
        if not session_id:
            return redirect(url_for('index'))
    
    # Check if session exists in database
    job_info = db_manager.get_job_status(session_id)
    if not job_info:
        return redirect(url_for('index'))
    
    return render_template('progress.html', session_id=session_id)

@app.route('/api/progress/<session_id>')
def get_progress(session_id):
    """API endpoint to get job progress"""
    job_info = db_manager.get_job_status(session_id)
    if not job_info:
        return jsonify({'error': 'Session not found'}), 404
    
    # Convert database row to dict format expected by frontend
    status = {
        'status': job_info['status'],
        'progress': job_info['progress'],
        'message': job_info['message'],
        'result_path': job_info['result_path'],
        'error': job_info['error']
    }
    return jsonify(status)

@app.route('/results')
@app.route('/results/<session_id>')
def results(session_id=None):
    """Third page: Show generation results"""
    if not session_id:
        session_id = session.get('session_id')
        if not session_id:
            return redirect(url_for('index'))
    
    job_info = db_manager.get_job_status(session_id)
    if not job_info:
        return redirect(url_for('index'))
    
    if job_info['status'] != 'completed':
        return redirect(url_for('progress', session_id=session_id))
    
    return render_template('results.html', 
                         session_id=session_id,
                         result_path=job_info['result_path'])

@app.route('/api/results/<session_id>')
def get_results(session_id):
    """API endpoint to get result files"""
    job_info = db_manager.get_job_status(session_id)
    if not job_info:
        return jsonify({'error': 'Session not found'}), 404
    
    if job_info['status'] != 'completed':
        return jsonify({'error': 'Job not completed'}), 400
    
    result_path = job_info['result_path']
    if not result_path or not os.path.exists(result_path):
        return jsonify({'error': 'Result files not found'}), 404
    
    # List all files in result directory
    files = []
    for filename in os.listdir(result_path):
        file_path = os.path.join(result_path, filename)
        if os.path.isfile(file_path):
            # Determine file type
            if filename.startswith('original_'):
                file_type = 'original_image'
            elif filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
                file_type = 'image'
            elif filename.lower().endswith('.stl'):
                file_type = 'stl'
            else:
                file_type = 'other'
            
            file_info = {
                'name': filename,
                'path': file_path,
                'size': os.path.getsize(file_path),
                'type': file_type
            }
            files.append(file_info)
    
    return jsonify({'files': files})

@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files from result directories"""
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({'error': 'Session not found'}), 404
    
    job_info = db_manager.get_job_status(session_id)
    if not job_info:
        return jsonify({'error': 'Session not found'}), 404
    
    if job_info['status'] != 'completed':
        return jsonify({'error': 'Job not completed'}), 400
    
    result_path = job_info['result_path']
    if not result_path or not os.path.exists(result_path):
        return jsonify({'error': 'Result files not found'}), 404
    
    return send_from_directory(result_path, filename)

@app.route('/files/<session_id>/<path:filename>')
def serve_result_file(session_id, filename):
    """Serve result files with session ID in URL"""
    job_info = db_manager.get_job_status(session_id)
    if not job_info:
        return jsonify({'error': 'Session not found'}), 404
    
    if job_info['status'] != 'completed':
        return jsonify({'error': 'Job not completed'}), 400
    
    result_path = job_info['result_path']
    if not result_path or not os.path.exists(result_path):
        return jsonify({'error': 'Result files not found'}), 404
    
    file_path = os.path.join(result_path, filename)
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    return send_from_directory(result_path, filename)

def run_workflow(session_id, file_path, prompt_config):
    """Run the complete workflow in background thread"""
    with app.app_context():
        try:
            # Update status in database
            db_manager.update_job_status(
                session_id=session_id,
                status='generating_image',
                progress=10,
                message='Generating styled image...'
            )
            
            # Create workflow instance
            workflow = ImageTo3DWorkflow(original_image_path=file_path)
            
            # Update status
            db_manager.update_job_status(
                session_id=session_id,
                status='submitting_job',
                progress=30,
                message='Submitting 3D generation job...'
            )
            
            # Update status for polling
            db_manager.update_job_status(
                session_id=session_id,
                status='polling_job',
                progress=50,
                message='Waiting for 3D model generation...'
            )
            
            # Get max wait time from config
            max_wait_time = get_config_value('workflow.max_wait_time', 600)
            
            # Run complete workflow
            result_path = workflow.run_complete_workflow(
                image_path=file_path,
                style=prompt_config['selected_style'],
                max_wait_time=max_wait_time
            )
            
            # Update final status
            db_manager.update_job_status(
                session_id=session_id,
                status='completed',
                progress=100,
                message='Generation completed successfully!',
                result_path=result_path
            )
            
            # Update history status
            db_manager.update_history_status(session_id, 'completed')
            
        except Exception as e:
            # Update error status
            db_manager.update_job_status(
                session_id=session_id,
                status='error',
                progress=0,
                message=f'Error: {str(e)}',
                error=str(e)
            )
            
            # Update history status
            db_manager.update_history_status(session_id, 'error')

if __name__ == '__main__':
    # Get configuration values
    debug = get_config_value('app.debug', True)
    host = get_config_value('app.host', '0.0.0.0')
    port = get_config_value('app.port', 9000)
    
    # Validate configuration
    issues = config_manager.validate_config()
    if issues['warnings']:
        print("⚠️  Configuration warnings:")
        for warning in issues['warnings']:
            print(f"   - {warning}")
    
    if issues['errors']:
        print("❌ Configuration errors:")
        for error in issues['errors']:
            print(f"   - {error}")
        print("Please fix configuration errors before starting the application.")
        exit(1)
    
    print(f"🚀 Starting application on {host}:{port}")
    print(f"📁 Upload folder: {UPLOAD_FOLDER}")
    print(f"🗄️  Database: {get_config_value('database.path', 'app_data.db')}")
    
    app.run(debug=debug, host=host, port=port)
