from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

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