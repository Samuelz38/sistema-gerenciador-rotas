import sqlite3
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from functools import wraps
from flask import abort
from flask_login import current_user


app = Flask(__name__)
app.secret_key = 'chave_secreta_sql'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# --- Configuração do Banco de Dados ---
DATABASE = 'usuarios.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  
    return conn

def init_db():
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS User (
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                name VARCHAR(100) UNIQUE NOT NULL, 
                password TEXT NOT NULL,
                rank TEXT
            );
        ''')
        conn.commit()

# Inicializa o banco ao rodar o app
init_db()

class User(UserMixin):
    def __init__(self, id, name, rank):
        self.id = id
        self.name = name
        self.rank = rank

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    user_data = conn.execute('SELECT * FROM User WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    if user_data:
        return User(user_data['id'], user_data['name'], user_data['rank'])
    return None

# --- Rotas ---

@app.route('/')
@login_required
def home():
    return render_template('home.html', user=current_user)

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']
        rank = request.form['rank'] # Ex: 'Admin' ou 'Membro'
        
        try:
            with get_db_connection() as conn:
                conn.execute('INSERT INTO User (name, password, rank) VALUES (?, ?, ?)',
                             (name, password, rank))
                conn.commit()
            flash('Conta criada com sucesso!')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Este nome de usuário já existe.')
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']
        
        conn = get_db_connection()
        user_data = conn.execute('SELECT * FROM User WHERE name = ? AND password = ?',
                                 (name, password)).fetchone()
        conn.close()
        
        if user_data:
            user = User(user_data['id'], user_data['name'], user_data['rank'])
            login_user(user)
            return redirect(url_for('home'))
        
        flash('Usuário ou senha incorretos.')
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.rank != 'Admin':
            abort(403) 
        return f(*args, **kwargs)
    return decorated_function


@app.route('/painel-admin')
@login_required
@admin_required
def painel_admin():
    return render_template('admin.html')


@app.route('/admin/configuracoes-avancadas')
@login_required
@admin_required
def admin_configs():
    return "<h1>Configurações do Sistema</h1><p>Apenas admins chegam aqui.</p>"


@app.route('/admin/usuarios')
@login_required
@admin_required
def lista_usuarios():
    conn = get_db_connection()
    usuarios = conn.execute('SELECT id, name, rank FROM User').fetchall()
    conn.close()
    return render_template('lista_usuarios.html', usuarios=usuarios)


@app.errorhandler(403)
def access_denied(e):
    return "<h1>Acesso Negado</h1><p>Você precisa ser um Admin para ver esta página.</p>", 403


if __name__ == '__main__':
    app.run(debug=True)