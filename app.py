"""
Clínica Vida+ — Sistema de Gestão de Clínica (projeto fictício / estudo)
Flask + SQLite. Login com 3 níveis: recepcao, medico, admin.
"""
from __future__ import annotations

import hashlib
import logging
import os
import secrets
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta
from functools import wraps

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("clinica_vida_mais")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FLASK_ENV") == "production",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    DB_PATH=os.environ.get("DB_PATH", "database.db"),
    MAX_LOGIN_ATTEMPTS=5,
    LOCKOUT_MINUTES=15,
)

NIVEL_HIERARQUIA = {"recepcao": 1, "medico": 2, "admin": 3}
_login_attempts: dict[str, list[datetime]] = defaultdict(list)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def hash_senha(senha: str) -> str:
    # Projeto de estudo: SHA-256 + salt. Em produção use bcrypt/argon2.
    salt = os.environ.get("PASSWORD_SALT", "clinica_vida_mais_salt_2026")
    return hashlib.sha256(f"{salt}{senha}".encode()).hexdigest()


def dict_row(row):
    return dict(row) if row else None


def dict_rows(rows):
    return [dict(r) for r in rows]


def nivel_pode(nivel_usuario, nivel_minimo):
    return NIVEL_HIERARQUIA.get(nivel_usuario, 0) >= NIVEL_HIERARQUIA.get(nivel_minimo, 99)


def sessao_expirada():
    ultimo = session.get("ultimo_acesso")
    if not ultimo:
        return True
    try:
        return datetime.utcnow() - datetime.fromisoformat(ultimo) > timedelta(hours=8)
    except (ValueError, TypeError):
        return True


def login_required(f):
    @wraps(f)
    def d(*a, **kw):
        if "usuario_id" not in session:
            return redirect(url_for("index")) if not request.is_json else (jsonify({"erro": "Não autenticado."}), 401)
        if sessao_expirada():
            session.clear()
            return redirect(url_for("index")) if not request.is_json else (jsonify({"erro": "Não autenticado."}), 401)
        session["ultimo_acesso"] = datetime.utcnow().isoformat()
        session.modified = True
        return f(*a, **kw)
    return d


def nivel_required(nivel_minimo):
    def deco(f):
        @wraps(f)
        def d(*a, **kw):
            if "usuario_id" not in session:
                return jsonify({"erro": "Não autenticado."}), 401
            if sessao_expirada():
                session.clear()
                return jsonify({"erro": "Não autenticado."}), 401
            if not nivel_pode(session.get("nivel", "recepcao"), nivel_minimo):
                return jsonify({"erro": "Acesso negado. Nível insuficiente."}), 403
            return f(*a, **kw)
        return d
    return deco


# ---------------------------------------------------------------- banco
def init_db() -> None:
    with app.app_context():
        db = get_db()
        db.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL, nome TEXT, nivel TEXT DEFAULT 'recepcao',
            ativo INTEGER DEFAULT 1, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS medicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL,
            especialidade TEXT NOT NULL, crm TEXT UNIQUE, telefone TEXT,
            email TEXT, ativo INTEGER DEFAULT 1, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL,
            cpf TEXT UNIQUE, data_nascimento TEXT, telefone TEXT, email TEXT,
            convenio TEXT DEFAULT 'Particular', observacoes TEXT,
            ativo INTEGER DEFAULT 1, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS consultas (
            id INTEGER PRIMARY KEY AUTOINCREMENT, paciente_id INTEGER NOT NULL,
            medico_id INTEGER NOT NULL, data TEXT NOT NULL, hora TEXT NOT NULL,
            tipo TEXT DEFAULT 'Consulta', status TEXT DEFAULT 'agendada',
            motivo TEXT, valor REAL DEFAULT 0,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(paciente_id) REFERENCES pacientes(id),
            FOREIGN KEY(medico_id) REFERENCES medicos(id));
        CREATE TABLE IF NOT EXISTS prontuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, paciente_id INTEGER NOT NULL,
            consulta_id INTEGER, data TEXT NOT NULL, queixa TEXT, diagnostico TEXT,
            prescricao TEXT, medico_nome TEXT,
            FOREIGN KEY(paciente_id) REFERENCES pacientes(id));
        CREATE TABLE IF NOT EXISTS logs_acesso (
            id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id TEXT, ip TEXT,
            sucesso INTEGER, mensagem TEXT, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        """)
        db.commit()
        _seed(db)


def _senha_demo(uid, padrao):
    return os.environ.get("VIDA_SENHA_" + uid.upper().replace("-", "_"), padrao)


def _seed(db):
    if db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        if not any(k.startswith("VIDA_SENHA_") for k in os.environ):
            logger.warning("Usando senhas de demonstração padrão (públicas). Troque com VIDA_SENHA_<USUARIO>.")
        usuarios = [
            ("admin", _senha_demo("admin", "admin123"), "Administrador", "admin"),
            ("recepcao", _senha_demo("recepcao", "recepcao123"), "Ana Recepção", "recepcao"),
            ("dra.sofia", _senha_demo("dra.sofia", "sofia123"), "Dra. Sofia Mendes", "medico"),
            ("dr.carlos", _senha_demo("dr.carlos", "carlos123"), "Dr. Carlos Lima", "medico"),
        ]
        db.executemany("INSERT INTO usuarios (usuario_id, senha_hash, nome, nivel) VALUES (?,?,?,?)",
                       [(u, hash_senha(s), n, nv) for u, s, n, nv in usuarios])
    if db.execute("SELECT COUNT(*) FROM medicos").fetchone()[0] == 0:
        db.executemany("INSERT INTO medicos (nome, especialidade, crm, telefone, email) VALUES (?,?,?,?,?)", [
            ("Dra. Sofia Mendes", "Clínica Geral", "CRM-SP 123456", "(11) 99901-0001", "sofia@clinicavidamais.com.br"),
            ("Dr. Carlos Lima", "Cardiologia", "CRM-SP 234567", "(11) 99901-0002", "carlos@clinicavidamais.com.br"),
            ("Dra. Juliana Rocha", "Pediatria", "CRM-SP 345678", "(11) 99901-0003", "juliana@clinicavidamais.com.br"),
            ("Dr. Rafael Torres", "Ortopedia", "CRM-SP 456789", "(11) 99901-0004", "rafael@clinicavidamais.com.br"),
            ("Dra. Beatriz Almeida", "Dermatologia", "CRM-SP 567890", "(11) 99901-0005", "beatriz@clinicavidamais.com.br"),
        ])
    if db.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 0:
        db.executemany("INSERT INTO pacientes (nome, cpf, data_nascimento, telefone, email, convenio) VALUES (?,?,?,?,?,?)", [
            ("Maria Silva", "123.456.789-00", "1985-03-12", "(11) 98801-1001", "maria@email.com", "Unimed"),
            ("João Pereira", "234.567.890-11", "1990-07-25", "(11) 98801-1002", "joao@email.com", "Particular"),
            ("Ana Costa", "345.678.901-22", "1978-11-08", "(11) 98801-1003", "ana@email.com", "Amil"),
            ("Pedro Santos", "456.789.012-33", "2001-01-30", "(11) 98801-1004", "pedro@email.com", "Particular"),
            ("Lucia Ferreira", "567.890.123-44", "1965-05-17", "(11) 98801-1005", "lucia@email.com", "SulAmérica"),
            ("Gabriel Oliveira", "678.901.234-55", "2015-09-02", "(11) 98801-1006", "gabriel@email.com", "Unimed"),
        ])
    if db.execute("SELECT COUNT(*) FROM consultas").fetchone()[0] == 0:
        hoje = date.today().isoformat()
        db.executemany("INSERT INTO consultas (paciente_id, medico_id, data, hora, tipo, status, motivo, valor) VALUES (?,?,?,?,?,?,?,?)", [
            (1, 1, hoje, "09:00", "Consulta", "confirmada", "Check-up anual", 180.0),
            (2, 2, hoje, "10:30", "Retorno", "agendada", "Acompanhamento pressão", 150.0),
            (3, 3, hoje, "14:00", "Consulta", "agendada", "Consulta pediátrica (filho)", 200.0),
            (4, 4, hoje, "15:30", "Consulta", "confirmada", "Dor no joelho", 220.0),
            (5, 5, hoje, "16:00", "Consulta", "agendada", "Avaliação de pele", 250.0),
            (6, 1, hoje, "11:00", "Retorno", "realizada", "Retorno check-up", 0.0),
        ])
    if db.execute("SELECT COUNT(*) FROM prontuarios").fetchone()[0] == 0:
        db.execute("INSERT INTO prontuarios (paciente_id, consulta_id, data, queixa, diagnostico, prescricao, medico_nome) VALUES (?,?,?,?,?,?,?)",
                   (6, 6, date.today().isoformat(), "Retorno de rotina", "Paciente estável, sem queixas", "Manter hábitos saudáveis, retorno em 6 meses", "Dra. Sofia Mendes"))
    db.commit()


# ---------------------------------------------------------------- erros
@app.errorhandler(403)
def e403(e):
    return (jsonify({"erro": "Acesso negado."}), 403) if request.is_json else (render_template("403.html"), 403)


@app.errorhandler(404)
def e404(e):
    return (jsonify({"erro": "Recurso não encontrado."}), 404) if request.is_json else (render_template("404.html"), 404)


@app.errorhandler(500)
def e500(e):
    logger.exception("Erro interno: %s", e)
    return (jsonify({"erro": "Erro interno do servidor."}), 500) if request.is_json else (render_template("500.html"), 500)


# ---------------------------------------------------------------- páginas
@app.route("/")
def index():
    if "usuario_id" in session and not sessao_expirada():
        return redirect(url_for("dashboard"))
    session.clear()
    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@app.route("/pacientes")
@login_required
def pacientes_page():
    return render_template("pacientes.html", pacientes=dict_rows(get_db().execute("SELECT * FROM pacientes ORDER BY nome").fetchall()))


@app.route("/medicos")
@login_required
def medicos_page():
    return render_template("medicos.html", medicos=dict_rows(get_db().execute("SELECT * FROM medicos ORDER BY nome").fetchall()))


@app.route("/consultas")
@login_required
def consultas_page():
    rows = get_db().execute("""
        SELECT c.*, p.nome AS paciente, m.nome AS medico, m.especialidade
        FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
        JOIN medicos m ON m.id=c.medico_id ORDER BY c.data, c.hora""").fetchall()
    return render_template("consultas.html", consultas=dict_rows(rows))


@app.route("/agenda")
@login_required
def agenda_page():
    hoje = date.today().isoformat()
    rows = get_db().execute("""
        SELECT c.*, p.nome AS paciente, m.nome AS medico, m.especialidade
        FROM consultas c JOIN pacientes p ON p.id=c.paciente_id
        JOIN medicos m ON m.id=c.medico_id WHERE c.data=? ORDER BY c.hora""", (hoje,)).fetchall()
    return render_template("agenda.html", consultas=dict_rows(rows), hoje=hoje)


@app.route("/prontuario/<int:paciente_id>")
@login_required
def prontuario_page(paciente_id):
    p = dict_row(get_db().execute("SELECT * FROM pacientes WHERE id=?", (paciente_id,)).fetchone())
    if not p:
        return render_template("404.html"), 404
    pront = dict_rows(get_db().execute("SELECT * FROM prontuarios WHERE paciente_id=? ORDER BY data DESC", (paciente_id,)).fetchall())
    return render_template("prontuario.html", paciente=p, prontuarios=pront)


# ---------------------------------------------------------------- API auth
@app.route("/api/login", methods=["POST"])
def api_login():
    if "usuario_id" in session:
        return jsonify({"sucesso": False, "mensagem": "Já autenticado."}), 400
    dados = request.get_json(silent=True) or {}
    uid, senha, ip = dados.get("id", "").strip(), dados.get("senha", ""), request.remote_addr
    if not uid or not senha:
        return jsonify({"sucesso": False, "mensagem": "Preencha todos os campos."}), 400
    tent = [t for t in _login_attempts[ip] if t > datetime.utcnow() - timedelta(minutes=app.config["LOCKOUT_MINUTES"])]
    _login_attempts[ip] = tent
    if len(tent) >= app.config["MAX_LOGIN_ATTEMPTS"]:
        return jsonify({"sucesso": False, "mensagem": f"Muitas tentativas. Tente novamente em {app.config['LOCKOUT_MINUTES']} minutos."}), 429
    row = get_db().execute("SELECT * FROM usuarios WHERE usuario_id=? AND ativo=1", (uid,)).fetchone()
    u = dict_row(row)
    if u and u["senha_hash"] == hash_senha(senha):
        _login_attempts.pop(ip, None)
        session.clear()
        session.permanent = True
        session.update({"usuario_id": u["usuario_id"], "nome": u["nome"], "nivel": u["nivel"],
                        "ultimo_acesso": datetime.utcnow().isoformat()})
        get_db().execute("INSERT INTO logs_acesso (usuario_id, ip, sucesso, mensagem) VALUES (?,?,1,?)", (uid, ip, "Acesso concedido."))
        get_db().commit()
        return jsonify({"sucesso": True, "mensagem": "Acesso concedido. Bem-vindo à Clínica Vida+.", "usuario": u["nome"], "nivel": u["nivel"], "redirect": "/dashboard"}), 200
    _login_attempts[ip].append(datetime.utcnow())
    get_db().execute("INSERT INTO logs_acesso (usuario_id, ip, sucesso, mensagem) VALUES (?,?,0,?)", (uid, ip, "Credenciais inválidas."))
    get_db().commit()
    return jsonify({"sucesso": False, "mensagem": "Credenciais inválidas. Tente novamente."}), 401


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"sucesso": True, "redirect": "/"}), 200


@app.route("/api/sessao")
@login_required
def api_sessao():
    return jsonify({"usuario_id": session.get("usuario_id"), "nome": session.get("nome"), "nivel": session.get("nivel")})


@app.route("/api/dashboard/resumo")
@login_required
def api_dashboard_resumo():
    db = get_db()
    hoje = date.today().isoformat()
    metricas = {
        "consultas_hoje": db.execute("SELECT COUNT(*) FROM consultas WHERE data=?", (hoje,)).fetchone()[0],
        "total_pacientes": db.execute("SELECT COUNT(*) FROM pacientes WHERE ativo=1").fetchone()[0],
        "total_medicos": db.execute("SELECT COUNT(*) FROM medicos WHERE ativo=1").fetchone()[0],
        "consultas_mes": db.execute("SELECT COUNT(*) FROM consultas WHERE strftime('%Y-%m', data)=strftime('%Y-%m','now')").fetchone()[0],
        "receita_mes": db.execute("SELECT COALESCE(SUM(valor),0) FROM consultas WHERE strftime('%Y-%m', data)=strftime('%Y-%m','now') AND status IN ('realizada','confirmada')").fetchone()[0],
        "consultas_pendentes": db.execute("SELECT COUNT(*) FROM consultas WHERE status='agendada'").fetchone()[0],
    }
    proximas = db.execute("""
        SELECT c.*, p.nome AS paciente, m.nome AS medico, m.especialidade FROM consultas c
        JOIN pacientes p ON p.id=c.paciente_id JOIN medicos m ON m.id=c.medico_id
        WHERE c.data>=? ORDER BY c.data, c.hora LIMIT 8""", (hoje,)).fetchall()
    return jsonify({"metricas": metricas, "proximas": dict_rows(proximas)})


# ---------------------------------------------------------------- API CRUD
@app.route("/api/pacientes", methods=["GET"])
@login_required
def api_pacientes():
    return jsonify(dict_rows(get_db().execute("SELECT * FROM pacientes ORDER BY nome").fetchall()))


@app.route("/api/pacientes", methods=["POST"])
@login_required
def api_paciente_criar():
    d = request.get_json(silent=True) or {}
    if not d.get("nome"):
        return jsonify({"erro": "Nome é obrigatório."}), 400
    try:
        get_db().execute("INSERT INTO pacientes (nome, cpf, data_nascimento, telefone, email, convenio, observacoes) VALUES (?,?,?,?,?,?,?)",
                         (d["nome"], d.get("cpf"), d.get("data_nascimento"), d.get("telefone"), d.get("email"), d.get("convenio", "Particular"), d.get("observacoes", "")))
        get_db().commit()
        return jsonify({"sucesso": True}), 201
    except sqlite3.IntegrityError:
        return jsonify({"erro": "CPF já cadastrado."}), 409


@app.route("/api/medicos", methods=["GET"])
@login_required
def api_medicos():
    return jsonify(dict_rows(get_db().execute("SELECT * FROM medicos ORDER BY nome").fetchall()))


@app.route("/api/medicos", methods=["POST"])
@login_required
def api_medico_criar():
    d = request.get_json(silent=True) or {}
    if not all(d.get(c) for c in ["nome", "especialidade"]):
        return jsonify({"erro": "Nome e especialidade são obrigatórios."}), 400
    try:
        get_db().execute("INSERT INTO medicos (nome, especialidade, crm, telefone, email) VALUES (?,?,?,?,?)",
                         (d["nome"], d["especialidade"], d.get("crm"), d.get("telefone"), d.get("email")))
        get_db().commit()
        return jsonify({"sucesso": True}), 201
    except sqlite3.IntegrityError:
        return jsonify({"erro": "CRM já cadastrado."}), 409


@app.route("/api/consultas", methods=["GET"])
@login_required
def api_consultas():
    rows = get_db().execute("""
        SELECT c.*, p.nome AS paciente, m.nome AS medico, m.especialidade FROM consultas c
        JOIN pacientes p ON p.id=c.paciente_id JOIN medicos m ON m.id=c.medico_id
        ORDER BY c.data, c.hora""").fetchall()
    return jsonify(dict_rows(rows))


@app.route("/api/consultas", methods=["POST"])
@login_required
def api_consulta_criar():
    d = request.get_json(silent=True) or {}
    if not all(d.get(c) for c in ["paciente_id", "medico_id", "data", "hora"]):
        return jsonify({"erro": "Paciente, médico, data e hora são obrigatórios."}), 400
    get_db().execute("INSERT INTO consultas (paciente_id, medico_id, data, hora, tipo, status, motivo, valor) VALUES (?,?,?,?,?,?,?,?)",
                     (d["paciente_id"], d["medico_id"], d["data"], d["hora"], d.get("tipo", "Consulta"), "agendada", d.get("motivo", ""), d.get("valor", 0)))
    get_db().commit()
    return jsonify({"sucesso": True}), 201


@app.route("/api/consultas/<int:cid>/status", methods=["PUT"])
@login_required
def api_consulta_status(cid):
    d = request.get_json(silent=True) or {}
    if d.get("status") not in {"agendada", "confirmada", "realizada", "cancelada"}:
        return jsonify({"erro": "Status inválido."}), 400
    get_db().execute("UPDATE consultas SET status=? WHERE id=?", (d["status"], cid))
    get_db().commit()
    return jsonify({"sucesso": True})


@app.route("/api/prontuarios", methods=["POST"])
@login_required
def api_prontuario_criar():
    d = request.get_json(silent=True) or {}
    if not all(d.get(c) for c in ["paciente_id", "data"]):
        return jsonify({"erro": "Paciente e data são obrigatórios."}), 400
    get_db().execute("INSERT INTO prontuarios (paciente_id, consulta_id, data, queixa, diagnostico, prescricao, medico_nome) VALUES (?,?,?,?,?,?,?)",
                     (d["paciente_id"], d.get("consulta_id"), d["data"], d.get("queixa", ""), d.get("diagnostico", ""), d.get("prescricao", ""), session.get("nome", "")))
    get_db().commit()
    return jsonify({"sucesso": True}), 201


@app.route("/health")
def health():
    return jsonify({"status": "ok", "servico": "clinica-vida-mais"})


init_db()

if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_ENV") != "production", port=int(os.environ.get("PORT", 5000)))
