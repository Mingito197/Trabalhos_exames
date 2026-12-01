from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost/gestao_de_exames"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "BrenoNR"

db = SQLAlchemy(app)

# -----------------------
# MODELOS
# -----------------------

class Aluno(db.Model):
    __tablename__ = "alunos"

    id = db.Column(db.Integer, primary_key=True)
    numero_aluno = db.Column(db.String(20))
    nome = db.Column(db.String(255))
    email = db.Column(db.String(255))
    turma = db.Column(db.String(50))


class Questao(db.Model):
    __tablename__ = "questoes"

    id = db.Column(db.Integer, primary_key=True)
    texto = db.Column(db.Text)
    tipo = db.Column(db.String(50))
    opcoes_json = db.Column(db.Text)
    resposta_correta = db.Column(db.Text)
    dificuldade = db.Column(db.String(20))
    disciplina = db.Column(db.String(100))


class Exame(db.Model):
    __tablename__ = "exames"

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(255))
    data_hora_inicio = db.Column(db.String(100))
    duracao_minutos = db.Column(db.Integer)
    criado_por = db.Column(db.String(100))

# -----------------------
# LOGIN
# -----------------------

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        if username == "Breno" and password == "BrenoNR":
            return redirect("/dashboard")

        return "Utilizador ou palavra-passe incorretos"

    return render_template("login.html")

# -----------------------
# DASHBOARD
# -----------------------

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

# -----------------------
# ALUNOS
# -----------------------

@app.route("/alunos")
def alunos():

    lista = Aluno.query.all()

    return render_template(
        "alunos.html",
        alunos=lista
    )


@app.route("/adicionar_aluno", methods=["GET", "POST"])
def adicionar_aluno():

    if request.method == "POST":

        novo = Aluno(
            numero_aluno=request.form["numero_aluno"],
            nome=request.form["nome"],
            email=request.form["email"],
            turma=request.form["turma"]
        )

        db.session.add(novo)
        db.session.commit()

        return redirect("/alunos")

    return render_template("adicionar_aluno.html")


@app.route("/apagar_aluno/<int:id>")
def apagar_aluno(id):

    aluno = Aluno.query.get(id)

    if aluno:
        db.session.delete(aluno)
        db.session.commit()

    return redirect("/alunos")

# -----------------------
# QUESTÕES
# -----------------------

@app.route("/questoes")
def questoes():

    lista = Questao.query.all()

    return render_template(
        "questoes.html",
        questoes=lista
    )


@app.route("/adicionar_questao", methods=["GET", "POST"])
def adicionar_questao():

    if request.method == "POST":

        questao = Questao(
            texto=request.form["texto"],
            tipo=request.form["tipo"],
            opcoes_json=request.form["opcoes_json"],
            resposta_correta=request.form["resposta_correta"],
            dificuldade=request.form["dificuldade"],
            disciplina=request.form["disciplina"]
        )

        db.session.add(questao)
        db.session.commit()

        return redirect("/questoes")

    return render_template("adicionar_questao.html")


@app.route("/apagar_questao/<int:id>")
def apagar_questao(id):

    questao = Questao.query.get(id)

    if questao:
        db.session.delete(questao)
        db.session.commit()

    return redirect("/questoes")

# -----------------------
# EXAMES
# -----------------------

@app.route("/exames")
def exames():

    lista = Exame.query.all()

    return render_template(
        "exames.html",
        exames=lista
    )


@app.route("/adicionar_exame", methods=["GET", "POST"])
def adicionar_exame():

    if request.method == "POST":

        exame = Exame(
            titulo=request.form["titulo"],
            data_hora_inicio=request.form["data_hora_inicio"],
            duracao_minutos=request.form["duracao_minutos"],
            criado_por=request.form["criado_por"]
        )

        db.session.add(exame)
        db.session.commit()

        return redirect("/exames")

    return render_template("adicionar_exame.html")


@app.route("/apagar_exame/<int:id>")
def apagar_exame(id):

    exame = Exame.query.get(id)

    if exame:
        db.session.delete(exame)
        db.session.commit()

    return redirect("/exames")

# -----------------------
# RESULTADOS
# -----------------------

@app.route("/resultados")
def resultados():
    return render_template("resultados.html")

# -----------------------
# PROVA
# -----------------------

@app.route("/realizar_prova")
def realizar_prova():
    return render_template("realizar_prova.html")

# -----------------------
# RESPOSTAS
# -----------------------

@app.route("/respostas")
def respostas():
    return render_template("respostas.html")

# -----------------------
# SUBMISSOES
# -----------------------

@app.route("/submissoes")
def submissoes():
    return render_template("submissoes_exame.html")

# -----------------------
# EXAME QUESTOES
# -----------------------

@app.route("/exame_questoes")
def exame_questoes():
    return render_template("exame_questoes.html")

# -----------------------
# TESTE MYSQL
# -----------------------

@app.route("/teste")
def teste():

    alunos = Aluno.query.all()

    texto = ""

    for aluno in alunos:
        texto += f"{aluno.nome}<br>"

    return texto

# -----------------------
# INICIAR
# -----------------------

if __name__ == "__main__":
    app.run(debug=True)