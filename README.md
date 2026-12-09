# AI Study Buddy

> **Note:** This is a **prototype**, the platform development is in progress. Features and content may change as the project evolves.  
> **Prototype Link:** [https://ai-studybuddy.streamlit.app](https://ai-studybuddy.streamlit.app) (It takes some time to load)

## Overview  
AI Study Buddy is a **web-based learning platform** that empowers students to develop **AI literacy** and **use AI responsibly in their learning process**. By combining **foundational AI knowledge** with **guided reflection on personal usage habits**, the platform helps students harness AI’s benefits strategically while supporting cognitive growth and fostering independent learning skills.

The platform is grounded in:  
- **Motivation Theories**  
- **AI Literacy Framework (Long & Magerko, 2020)**  
- **Piaget’s Cognitive Constructivism**  

Together, these theoretical foundations support students in balancing AI’s benefits with their own cognitive development.  

Reference: Long, D., & Magerko, B. (2020). What is AI literacy? competencies and design considerations. In Proceedings of the 2020 CHI conference on human factors in computing systems. https://doi.org/10.1145/3313831.3376727

---

## Features  
- 📖 **AI Literacy Modules** – Learn essential AI concepts and responsible usage strategies.  
- ✍️ **AI Usage Reflection** – Reflect on your personal AI usage and receive personalized feedback.  
- 🎯 **AI Challenges & Activities** – Engage in practical exercises to strengthen AI literacy.  
- 💬 **AI Community Forum** – Share insights, ask questions, and learn from peers.  
- ⚡ **Dynamic AI Support** – Integrates **google-genai API** to generate AI usage assessment questions and personalized advice.  

---

## Tech Stack  
- **Python**  
- **Streamlit** – for building a clean and interactive web interface  
- **google-genai API** – for dynamic question generation & personalized recommendations  

## Local PostgreSQL reflection demo

Use Python 3.12 and Docker Compose. These steps run the English Streamlit app with a persistent synthetic learner on loopback. On a fresh checkout, create an ignored local configuration once.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
(umask 077; set -C; sed "s/^PGPASSWORD=$/PGPASSWORD=$(openssl rand -hex 24)/" .env.example > .env)
```

From the repository root, start the database, load the local environment into the shell, apply migrations, and run the app.

```bash
docker compose up -d --wait
set -a
source .env
set +a
.venv/bin/python -m studybuddy.database
.venv/bin/python -m streamlit run Home.py --server.address=127.0.0.1
```

In AI Usage Reflection, save an example journal, choose the predefined questionnaire, and submit it. Reopen the app to see the saved history. To try the second synthetic learner, restart the app with `STUDYBUDDY_DEMO_USER=demo-b` in its process environment. The selector is server-side and applies to every browser connected to that process. Use synthetic content only. With the variable unset, Reflection keeps the original temporary session mode.

Run the following in the configured shell. The integration suite creates and removes its own randomly named databases. Stopping the development database with `docker compose stop` preserves its volume.

```bash
STUDYBUDDY_TEST_POSTGRES=1 .venv/bin/python -m pytest -q
```

See the [database schema and migration guide](docs/DATABASE.md).

## Structured Gemini feedback

Run migrations after pulling develop. The predefined quiz and local report summary work without a key. To exercise the new service offline, run `.venv/bin/python -m evaluation.replay`. For saved operational metrics, load the local database environment and run `.venv/bin/python -m evaluation.metrics`. In the app, explicit generation actions use the server's configured Gemini credentials and may incur provider charges. See [LLM contracts and metrics](docs/LLM_SERVICE.md).
