from __future__ import annotations

import json
import sqlite3
from functools import wraps
from pathlib import Path

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "exames.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = "alterar-em-producao"


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql: str, parameters=()) -> list[sqlite3.Row]:
    return get_db().execute(sql, parameters).fetchall()


def execute(sql: str, parameters=()) -> int:
    db = get_db()
    cursor = db.execute(sql, parameters)
    db.commit()
    return cursor.lastrowid


def init_db() -> None:
    get_db().executescript(
        """
        CREATE TABLE IF NOT EXISTS utilizadores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('operador', 'admin'))
        );
        CREATE TABLE IF NOT EXISTS turmas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL
        );
        CREATE TABLE IF NOT EXISTS questoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            texto TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('multipla-escolha', 'dissertativa', 'verdadeiro-falso')),
            opcoes_json TEXT,
            resposta_correta TEXT,
            dificuldade TEXT NOT NULL,
            disciplina TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS exames (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            data_hora_inicio TEXT,
            duracao_minutos INTEGER NOT NULL,
            criado_por INTEGER,
            FOREIGN KEY(criado_por) REFERENCES utilizadores(id)
        );
        CREATE TABLE IF NOT EXISTS exame_questoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exame_id INTEGER NOT NULL,
            questao_id INTEGER NOT NULL,
            pontuacao REAL NOT NULL,
            ordem INTEGER NOT NULL,
            UNIQUE(exame_id, questao_id),
            FOREIGN KEY(exame_id) REFERENCES exames(id) ON DELETE CASCADE,
            FOREIGN KEY(questao_id) REFERENCES questoes(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS alunos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_aluno TEXT UNIQUE NOT NULL,
            nome TEXT NOT NULL,
            email TEXT NOT NULL,
            turma_id INTEGER,
            FOREIGN KEY(turma_id) REFERENCES turmas(id)
        );
        CREATE TABLE IF NOT EXISTS inscricoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exame_id INTEGER NOT NULL,
            aluno_id INTEGER NOT NULL,
            UNIQUE(exame_id, aluno_id),
            FOREIGN KEY(exame_id) REFERENCES exames(id) ON DELETE CASCADE,
            FOREIGN KEY(aluno_id) REFERENCES alunos(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS submissoes_exame (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exame_id INTEGER NOT NULL,
            aluno_id INTEGER NOT NULL,
            data_submissao TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            pontuacao_total REAL NOT NULL DEFAULT 0,
            estado TEXT NOT NULL DEFAULT 'concluida',
            FOREIGN KEY(exame_id) REFERENCES exames(id) ON DELETE CASCADE,
            FOREIGN KEY(aluno_id) REFERENCES alunos(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS respostas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submissao_id INTEGER NOT NULL,
            questao_id INTEGER NOT NULL,
            resposta_dada TEXT,
            pontuacao_atribuida REAL NOT NULL DEFAULT 0,
            FOREIGN KEY(submissao_id) REFERENCES submissoes_exame(id) ON DELETE CASCADE,
            FOREIGN KEY(questao_id) REFERENCES questoes(id) ON DELETE CASCADE
        );
        """
    )
    get_db().commit()


def seed_db() -> None:
    if query("SELECT id FROM utilizadores LIMIT 1"):
        return

    execute(
        "INSERT INTO utilizadores (nome, username, password_hash, role) VALUES (?, ?, ?, ?)",
        ("Administrador", "admin", generate_password_hash("admin123"), "admin"),
    )
    execute(
        "INSERT INTO utilizadores (nome, username, password_hash, role) VALUES (?, ?, ?, ?)",
        ("Operador", "operador", generate_password_hash("operador123"), "operador"),
    )
    execute("INSERT INTO turmas (nome) VALUES (?)", ("GPSI 12 A",))
    execute("INSERT INTO turmas (nome) VALUES (?)", ("GPSI 12 B",))
    execute(
        "INSERT INTO alunos (numero_aluno, nome, email, turma_id) VALUES (?, ?, ?, ?)",
        ("2026001", "Ana Silva", "ana@escola.pt", 1),
    )
    execute(
        "INSERT INTO alunos (numero_aluno, nome, email, turma_id) VALUES (?, ?, ?, ?)",
        ("2026002", "Joao Santos", "joao@escola.pt", 1),
    )

    questions = [
        (
            "Qual linguagem utilizamos no backend desta aplicação?",
            "multipla-escolha",
            json.dumps(["Java", "Python", "C#", "PHP"]),
            "Python",
            "facil",
            "PSI",
        ),
        (
            "O Flask é um framework web para Python.",
            "verdadeiro-falso",
            json.dumps(["Verdadeiro", "Falso"]),
            "Verdadeiro",
            "facil",
            "PSI",
        ),
        (
            "Explique a finalidade de uma base de dados.",
            "dissertativa",
            None,
            None,
            "medio",
            "PSI",
        ),
    ]
    for question in questions:
        execute(
            """
            INSERT INTO questoes (texto, tipo, opcoes_json, resposta_correta, dificuldade, disciplina)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            question,
        )

    exame_id = execute(
        "INSERT INTO exames (titulo, data_hora_inicio, duracao_minutos, criado_por) VALUES (?, ?, ?, ?)",
        ("Teste de Avaliação PSI", "2026-12-10 09:00", 60, 1),
    )
    for ordem, (questao_id, pontuacao) in enumerate([(1, 4), (2, 3), (3, 3)], start=1):
        execute(
            "INSERT INTO exame_questoes (exame_id, questao_id, pontuacao, ordem) VALUES (?, ?, ?, ?)",
            (exame_id, questao_id, pontuacao, ordem),
        )
    execute("INSERT INTO inscricoes (exame_id, aluno_id) VALUES (?, ?)", (exame_id, 1))
    execute("INSERT INTO inscricoes (exame_id, aluno_id) VALUES (?, ?)", (exame_id, 2))


@app.before_request
def startup() -> None:
    init_db()
    seed_db()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") not in roles:
                flash("Nao tem autorizacao para realizar esta operacao.", "error")
                return redirect(url_for("index"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", title="Pagina nao encontrada", message="O recurso solicitado nao existe."), 404


@app.errorhandler(500)
def internal_error(error):
    get_db().rollback()
    app.logger.exception("Erro interno", exc_info=error)
    return render_template("error.html", title="Erro interno", message="Ocorreu um erro inesperado."), 500


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = query("SELECT * FROM utilizadores WHERE username = ?", (username,))
        if user and check_password_hash(user[0]["password_hash"], password):
            session["user_id"] = user[0]["id"]
            session["username"] = user[0]["username"]
            session["role"] = user[0]["role"]
            session["name"] = user[0]["nome"]
            flash("Sessao iniciada com sucesso.", "success")
            return redirect(url_for("index"))
        flash("Credenciais invalidas.", "error")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Sessao terminada.", "success")
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    stats = {
        "questoes": query("SELECT COUNT(*) AS total FROM questoes")[0]["total"],
        "exames": query("SELECT COUNT(*) AS total FROM exames")[0]["total"],
        "alunos": query("SELECT COUNT(*) AS total FROM alunos")[0]["total"],
        "submissoes": query("SELECT COUNT(*) AS total FROM submissoes_exame")[0]["total"],
    }
    return render_template("index.html", stats=stats)


@app.route("/questoes")
@login_required
def questoes():
    return render_template("questoes.html", questoes=query("SELECT * FROM questoes ORDER BY id"))


@app.route("/questoes/nova", methods=["GET", "POST"])
@login_required
@role_required("operador", "admin")
def nova_questao():
    if request.method == "POST":
        texto = request.form.get("texto", "").strip()
        tipo = request.form.get("tipo", "")
        dificuldade = request.form.get("dificuldade", "").strip()
        disciplina = request.form.get("disciplina", "").strip()
        opcoes = [value.strip() for value in request.form.getlist("opcoes") if value.strip()]
        resposta = request.form.get("resposta_correta", "").strip() or None
        if not texto or tipo not in {"multipla-escolha", "dissertativa", "verdadeiro-falso"}:
            flash("Preencha o texto e selecione um tipo valido.", "error")
            return redirect(url_for("nova_questao"))
        opcoes_json = json.dumps(opcoes) if tipo != "dissertativa" and opcoes else None
        execute(
            """
            INSERT INTO questoes (texto, tipo, opcoes_json, resposta_correta, dificuldade, disciplina)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (texto, tipo, opcoes_json, resposta, dificuldade, disciplina),
        )
        flash("Questao criada com sucesso.", "success")
        return redirect(url_for("questoes"))
    return render_template("nova_questao.html")


@app.route("/questoes/<int:questao_id>/editar", methods=["GET", "POST"])
@login_required
@role_required("operador", "admin")
def editar_questao(questao_id):
    questao_rows = query("SELECT * FROM questoes WHERE id = ?", (questao_id,))
    if not questao_rows:
        return render_template("error.html", title="Nao encontrado", message="Questao nao encontrada."), 404
    questao = questao_rows[0]
    if request.method == "POST":
        texto = request.form.get("texto", "").strip()
        tipo = request.form.get("tipo", "")
        dificuldade = request.form.get("dificuldade", "").strip()
        disciplina = request.form.get("disciplina", "").strip()
        opcoes = [value.strip() for value in request.form.getlist("opcoes") if value.strip()]
        resposta = request.form.get("resposta_correta", "").strip() or None
        if not texto:
            flash("O texto da questao e obrigatorio.", "error")
            return redirect(url_for("editar_questao", questao_id=questao_id))
        execute(
            """
            UPDATE questoes
            SET texto=?, tipo=?, opcoes_json=?, resposta_correta=?, dificuldade=?, disciplina=?
            WHERE id=?
            """,
            (texto, tipo, json.dumps(opcoes) if tipo != "dissertativa" and opcoes else None,
             resposta, dificuldade, disciplina, questao_id),
        )
        flash("Questao atualizada.", "success")
        return redirect(url_for("questoes"))
    opcoes = json.loads(questao["opcoes_json"]) if questao["opcoes_json"] else []
    return render_template("editar_questao.html", questao=questao, opcoes=opcoes)


@app.route("/questoes/<int:questao_id>/apagar", methods=["POST"])
@login_required
@role_required("admin")
def apagar_questao(questao_id):
    execute("DELETE FROM questoes WHERE id = ?", (questao_id,))
    flash("Questao removida.", "success")
    return redirect(url_for("questoes"))


@app.route("/exames")
@login_required
def exames():
    rows = query(
        """
        SELECT exames.*, utilizadores.nome AS criador,
               (SELECT COUNT(*) FROM exame_questoes WHERE exame_id = exames.id) AS total_questoes
        FROM exames
        LEFT JOIN utilizadores ON utilizadores.id = exames.criado_por
        ORDER BY exames.id DESC
        """
    )
    alunos = query("SELECT id, nome, numero_aluno FROM alunos ORDER BY nome")
    return render_template("exames.html", exames=rows, alunos=alunos)


@app.route("/exames/novo", methods=["GET", "POST"])
@login_required
@role_required("operador", "admin")
def novo_exame():
    questoes_disponiveis = query("SELECT * FROM questoes ORDER BY disciplina, texto")
    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        inicio = request.form.get("data_hora_inicio", "").strip() or None
        duracao = int(request.form.get("duracao_minutos", "0"))
        selected = request.form.getlist("questoes")
        if not titulo or duracao <= 0 or not selected:
            flash("Informe titulo, duracao e pelo menos uma questao.", "error")
            return redirect(url_for("novo_exame"))
        exame_id = execute(
            "INSERT INTO exames (titulo, data_hora_inicio, duracao_minutos, criado_por) VALUES (?, ?, ?, ?)",
            (titulo, inicio, duracao, session["user_id"]),
        )
        for ordem, questao_id in enumerate(selected, start=1):
            pontuacao = float(request.form.get(f"pontuacao_{questao_id}", "1"))
            execute(
                "INSERT INTO exame_questoes (exame_id, questao_id, pontuacao, ordem) VALUES (?, ?, ?, ?)",
                (exame_id, int(questao_id), pontuacao, ordem),
            )
        flash("Prova criada com sucesso.", "success")
        return redirect(url_for("exames"))
    return render_template("novo_exame.html", questoes=questoes_disponiveis)


@app.route("/turmas")
@login_required
@role_required("operador", "admin")
def turmas():
    return render_template(
        "turmas.html",
        turmas=query(
            "SELECT turmas.*, COUNT(alunos.id) AS total_alunos FROM turmas LEFT JOIN alunos ON alunos.turma_id = turmas.id GROUP BY turmas.id"
        ),
        alunos=query("SELECT alunos.*, turmas.nome AS turma_nome FROM alunos LEFT JOIN turmas ON turmas.id = alunos.turma_id"),
    )


@app.route("/turmas/nova", methods=["POST"])
@login_required
@role_required("operador", "admin")
def nova_turma():
    nome = request.form.get("nome", "").strip()
    if nome:
        try:
            execute("INSERT INTO turmas (nome) VALUES (?)", (nome,))
            flash("Turma criada.", "success")
        except sqlite3.IntegrityError:
            flash("Ja existe uma turma com esse nome.", "error")
    return redirect(url_for("turmas"))


@app.route("/alunos/novo", methods=["POST"])
@login_required
@role_required("operador", "admin")
def novo_aluno():
    numero = request.form.get("numero_aluno", "").strip()
    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    turma_id = request.form.get("turma_id") or None
    if numero and nome and email:
        try:
            execute(
                "INSERT INTO alunos (numero_aluno, nome, email, turma_id) VALUES (?, ?, ?, ?)",
                (numero, nome, email, int(turma_id) if turma_id else None),
            )
            flash("Aluno registado.", "success")
        except sqlite3.IntegrityError:
            flash("Numero de aluno ou dados ja existentes.", "error")
    return redirect(url_for("turmas"))


@app.route("/exames/<int:exame_id>/inscrever", methods=["POST"])
@login_required
@role_required("operador", "admin")
def inscrever_aluno(exame_id):
    aluno_id = request.form.get("aluno_id")
    if aluno_id:
        try:
            execute("INSERT INTO inscricoes (exame_id, aluno_id) VALUES (?, ?)", (exame_id, int(aluno_id)))
            flash("Aluno inscrito no exame.", "success")
        except sqlite3.IntegrityError:
            flash("O aluno ja esta inscrito neste exame.", "error")
    return redirect(url_for("exames"))


@app.route("/exames/<int:exame_id>/realizar", methods=["GET", "POST"])
@login_required
def realizar_exame(exame_id):
    exame_rows = query("SELECT * FROM exames WHERE id = ?", (exame_id,))
    if not exame_rows:
        return render_template("error.html", title="Nao encontrado", message="Exame nao encontrado."), 404
    exame = exame_rows[0]
    questoes_exame = query(
        """
        SELECT q.*, eq.pontuacao, eq.ordem
        FROM exame_questoes eq
        JOIN questoes q ON q.id = eq.questao_id
        WHERE eq.exame_id = ?
        ORDER BY eq.ordem
        """,
        (exame_id,),
    )

    if request.method == "POST":
        aluno_id = request.form.get("aluno_id")
        if not aluno_id:
            flash("Selecione o aluno.", "error")
            return redirect(url_for("realizar_exame", exame_id=exame_id))
        aluno_id = int(aluno_id)
        pontuacao_total = 0.0
        submissao_id = execute(
            "INSERT INTO submissoes_exame (exame_id, aluno_id, pontuacao_total, estado) VALUES (?, ?, 0, 'concluida')",
            (exame_id, aluno_id),
        )
        for questao in questoes_exame:
            resposta_dada = request.form.get(f"resposta_{questao['id']}", "").strip()
            pontuacao = 0.0
            if questao["tipo"] != "dissertativa":
                resposta_correta = (questao["resposta_correta"] or "").strip()
                if resposta_dada.casefold() == resposta_correta.casefold():
                    pontuacao = float(questao["pontuacao"])
            pontuacao_total += pontuacao
            execute(
                "INSERT INTO respostas (submissao_id, questao_id, resposta_dada, pontuacao_atribuida) VALUES (?, ?, ?, ?)",
                (submissao_id, questao["id"], resposta_dada, pontuacao),
            )
        execute(
            "UPDATE submissoes_exame SET pontuacao_total = ? WHERE id = ?",
            (pontuacao_total, submissao_id),
        )
        flash("Respostas submetidas e corrigidas.", "success")
        return redirect(url_for("resultado", submissao_id=submissao_id))

    for questao in questoes_exame:
        if questao["opcoes_json"]:
            questao["opcoes"] = json.loads(questao["opcoes_json"])
        else:
            questao["opcoes"] = []
    alunos = query("SELECT * FROM alunos ORDER BY nome")
    return render_template("realizar_exame.html", exame=exame, questoes=questoes_exame, alunos=alunos)


@app.route("/resultados")
@login_required
def resultados():
    relatorio = query(
        """
        SELECT s.id, s.pontuacao_total, s.estado, s.data_submissao,
               a.nome AS aluno_nome, a.numero_aluno,
               e.titulo AS exame_titulo
        FROM submissoes_exame s
        JOIN alunos a ON a.id = s.aluno_id
        JOIN exames e ON e.id = s.exame_id
        ORDER BY s.data_submissao DESC
        """
    )
    return render_template("resultados.html", relatorio=relatorio)


@app.route("/resultados/<int:submissao_id>")
@login_required
def resultado(submissao_id):
    cabecalho_rows = query(
        """
        SELECT s.*, a.nome AS aluno_nome, a.numero_aluno, e.titulo AS exame_titulo
        FROM submissoes_exame s
        JOIN alunos a ON a.id = s.aluno_id
        JOIN exames e ON e.id = s.exame_id
        WHERE s.id = ?
        """,
        (submissao_id,),
    )
    if not cabecalho_rows:
        return render_template("error.html", title="Nao encontrado", message="Resultado nao encontrado."), 404
    respostas = query(
        """
        SELECT r.*, q.texto, q.tipo, q.resposta_correta
        FROM respostas r
        JOIN questoes q ON q.id = r.questao_id
        WHERE r.submissao_id = ?
        """,
        (submissao_id,),
    )
    return render_template("resultado.html", cabecalho=cabecalho_rows[0], respostas=respostas)


@app.route("/relatorio/aluno")
@login_required
def relatorio_aluno():
    alunos = query(
        """
        SELECT a.id, a.numero_aluno, a.nome,
               COUNT(s.id) AS provas,
               COALESCE(ROUND(AVG(s.pontuacao_total), 2), 0) AS media
        FROM alunos a
        LEFT JOIN submissoes_exame s ON s.aluno_id = a.id
        GROUP BY a.id
        ORDER BY a.nome
        """
    )
    return render_template("relatorio_aluno.html", alunos=alunos)


@app.route("/relatorio/exame")
@login_required
def relatorio_exame():
    exames = query(
        """
        SELECT e.id, e.titulo,
               COUNT(s.id) AS submissoes,
               COALESCE(ROUND(AVG(s.pontuacao_total), 2), 0) AS media
        FROM exames e
        LEFT JOIN submissoes_exame s ON s.exame_id = e.id
        GROUP BY e.id
        ORDER BY e.id DESC
        """
    )
    return render_template("relatorio_exame.html", exames=exames)


if __name__ == "__main__":
    app.run(debug=True)
