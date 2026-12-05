# Clínica Vida+ — Sistema de Gestão de Clínica (projeto fictício)

Sistema web em Flask para uma clínica fictícia: agendamento de consultas, cadastro de pacientes e médicos, agenda do dia, prontuário simples e painel com métricas. Projeto de estudo / portfólio de Brayan Davi, estudante de ADS (Anhanguera).

> **Projeto demonstrativo.** A Clínica Vida+ não é uma clínica real. Pacientes, médicos, consultas e valores são fictícios.

## O que o sistema faz

- **Login com 3 níveis:** recepção, médico e admin
- **Bloqueio após 5 tentativas** de login por 15 minutos (por IP)
- **Sessões de 8 horas**, com cookies HttpOnly
- **Painel** com consultas de hoje, pacientes, médicos, consultas do mês e receita
- **Agenda do dia** e lista de consultas com status (agendada, confirmada, realizada, cancelada)
- **CRUD** de pacientes, médicos e consultas (API + telas)
- **Prontuário simples** por paciente (queixa, diagnóstico, prescrição)
- **Logs** de acesso

## Tecnologias

Python 3.12, Flask 3.1, SQLite, HTML/CSS/JavaScript (sem framework de front).

## Estrutura

```text
app/                  # app Flask (o sistema real)
  app.py              # Flask: config, serviços, rotas e APIs
  requirements.txt    # dependências com versão fixa
  Procfile            # comando do Render/gunicorn
  .env.example        # variáveis de ambiente (copie para .env)
  templates/          # login, dashboard, agenda, pacientes, medicos, consultas, prontuario, 403/404/500
  static/css/         # style.css, dashboard.css
  static/js/          # script.js (login), dashboard.js
demo/                 # demo estática para GitHub Pages (só visual, sem backend)
  index.html  style.css  app.js
COMO_PUBLICAR.md      # passo a passo para subir no GitHub e ligar o Pages
```

O banco `database.db` é criado sozinho na primeira execução (`init_db()` roda na importação do app e no `__main__`). Ele não vai para o GitHub (está no `.gitignore`).

## Como rodar localmente

```bash
cd app
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # opcional — preencha SECRET_KEY e PASSWORD_SALT
python app.py                    # abre em http://127.0.0.1:5000
```

Em produção (Render), configure `SECRET_KEY` e `PASSWORD_SALT` no painel e use `gunicorn app:app`. A rota `GET /health` responde `{"status": "ok"}` para o health check.

## Contas de demonstração

Senhas públicas e fictícias, só para testar localmente. Troque com as variáveis `VIDA_SENHA_<USUARIO>` (ex.: `VIDA_SENHA_ADMIN`).

| Usuário | Senha | Nível | Nome |
|---|---|---|---|
| admin | admin123 | admin | Administrador |
| recepcao | recepcao123 | recepção | Ana Recepção |
| dra.sofia | sofia123 | médico | Dra. Sofia Mendes |
| dr.carlos | carlos123 | médico | Dr. Carlos Lima |

## Segurança — leia antes de expor

Este é um projeto de estudo, não um sistema de produção:

- As senhas são guardadas com **SHA-256 + salt**. Em produção o correto é **bcrypt ou argon2** com salt aleatório por senha.
- As contas de demonstração têm senhas públicas. Troque todas antes de expor o app (variáveis `VIDA_SENHA_*`).
- A `SECRET_KEY` vem de variável de ambiente; sem ela, o Flask gera uma aleatória a cada reinício (as sessões não sobrevivem ao restart).
- O bloqueio de login é guardado em memória — com vários workers do gunicorn, cada um tem o seu próprio contador. Em produção, use Redis ou o banco para isso.
- Prontuário e dados de pacientes são fictícios aqui. Um sistema real de saúde precisa seguir a LGPD e as regras do CFM sobre prontuário eletrônico.
