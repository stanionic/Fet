from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import csv
from io import BytesIO

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///party.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class Party(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.String(50), nullable=False)
    photo = db.Column(db.String(200))
    drinks = db.Column(db.String(500))  # JSON string
    foods = db.Column(db.String(500))   # JSON string

class Participant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    food_choice = db.Column(db.String(100))
    drink_choice = db.Column(db.String(100))
    party_id = db.Column(db.Integer, db.ForeignKey('party.id'), nullable=False)

@app.route('/')
def index():
    parties = Party.query.all()
    return render_template('index.html', parties=parties)

@app.route('/party/<int:party_id>')
def party_detail(party_id):
    party = Party.query.get_or_404(party_id)
    return render_template('party_detail.html', party=party)

@app.route('/register/<int:party_id>', methods=['GET', 'POST'])
def register(party_id):
    party = Party.query.get_or_404(party_id)
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        food_choice = request.form['food_choice']
        drink_choice = request.form['drink_choice']
        participant = Participant(first_name=first_name, last_name=last_name,
                               food_choice=food_choice, drink_choice=drink_choice, party_id=party_id)
        db.session.add(participant)
        db.session.commit()
        flash('Ou enskri avèk siksè!')
        return redirect(url_for('index'))
    return render_template('register.html', party=party)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('admin_create'))
        flash('Non itilizatè oswa modpas la pa kòrèk')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/admin/create', methods=['GET', 'POST'])
@login_required
def admin_create():
    if request.method == 'POST':
        name = request.form['name']
        date = request.form['date']
        drinks = ','.join(request.form.getlist('drinks'))
        foods = ','.join(request.form.getlist('foods'))
        photo = request.files['photo']
        if photo:
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        else:
            filename = None
        party = Party(name=name, date=date, photo=filename, drinks=drinks, foods=foods)
        db.session.add(party)
        db.session.commit()
        flash('Fèt la kreye avèk siksè!')
        return redirect(url_for('admin_view'))
    return render_template('admin_create.html')

@app.route('/admin/view')
@login_required
def admin_view():
    parties = Party.query.all()
    return render_template('admin_view.html', parties=parties)

@app.route('/admin/participants/<int:party_id>')
@login_required
def admin_participants(party_id):
    party = Party.query.get_or_404(party_id)
    participants = Participant.query.filter_by(party_id=party_id).all()
    return render_template('admin_participants.html', party=party, participants=participants)

@app.route('/admin/download/<int:party_id>')
@login_required
def download_participants(party_id):
    party = Party.query.get_or_404(party_id)
    participants = Participant.query.filter_by(party_id=party_id).all()
    output = BytesIO()
    writer = csv.writer(output)
    writer.writerow(['Non', 'Siyati', 'Manje chwazi', 'Bwa chwazi'])
    for p in participants:
        writer.writerow([p.first_name, p.last_name, p.food_choice, p.drink_choice])
    output.seek(0)
    return send_file(output, mimetype='text/csv', download_name=f'participants_{party.name}.csv', as_attachment=True)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create default admin user if not exists
        admin = User.query.filter_by(username='Stan').first()
        if not admin:
            admin = User(username='Stan', password=generate_password_hash('StanParty1986'))
            db.session.add(admin)
            db.session.commit()
    app.run(debug=True)
