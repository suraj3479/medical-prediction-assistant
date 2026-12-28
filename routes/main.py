from flask import render_template
from flask_login import login_required, current_user
from routes import main_bp

@main_bp.route('/')
@main_bp.route('/home')
def home():
    return render_template('home.html')

@main_bp.route('/about')
def about():
    return render_template('about.html')