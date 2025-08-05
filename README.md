# 🧠 Node Management System

A Django-based project to manage nodes and directed edges, with support for pathfinding, task queuing, caching, and visualization.

---

## ✨ Features

- Create and connect **nodes** via **directed edges**
- Find paths synchronously or asynchronously (with Celery & Redis)
- Track async pathfinding tasks in the database
- Cache results using Redis
- Visualize the graph using `matplotlib`
- Full REST API with **Swagger UI**
- Unit tests using Django + `factory_boy`

---

## 🛠️ Setup Instructions

### 1. Clone the Project


### 2. Create and Activate a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # For Linux/macOS

# For Windows (use Command Prompt or PowerShell):
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 🛠️ Configuration

### 4. Apply Migrations

```bash
python manage.py migrate
```

---

## 🚀 Running the App

### 1. Start Redis

> Redis is required for Celery background jobs.

Install (if not installed):

```bash
# Ubuntu
sudo apt install redis
```

Then run:

```bash
redis-server
```

### 2. Start the Django Server

```bash
python manage.py runserver
```

### 3. Start the Celery Worker

In a new terminal window (keep Django and Redis running):

```bash
source .venv/bin/activate  # Re-activate if needed
celery -A node_Management worker --loglevel=info
```

---

## 📖 API Docs with Swagger

Once Django server is running, open:

```
http://127.0.0.1:8000/swagger/
```

This gives access to test and explore the following:

- **POST /api/create-node/**  
- **POST /api/connect-nodes/**  
- **GET /api/find-path/?from=A&to=B**  
- **GET /api/slow-find-path/?from=A&to=B**  
- **GET /api/get-slow-path-result/?task_id=<uuid>**

---

## 🧪 Running Tests

### Unit Tests

```bash
python manage.py test
```

---

## 🧠 Visualize the Graph

### Interactive Graph Plotting

Open Python shell:

```bash
python manage.py shell
```

Run:

```python
from node_app.visualize import visualize_graph
visualize_graph()
```

This will display a live directed graph using `matplotlib`.

---

## 📂 Project Structure

```
node_Management/
├── node_app/
│   ├── models.py
│   ├── views.py
│   ├── tasks.py
│   ├── serializers.py
│   ├── services/
│   ├── visualize.py
│   ├── tests/
│   └── factories.py
├── node_Management/
│   ├── settings.py
│   ├── celery.py
│   └── urls.py
├── manage.py
├── requirements.txt
├── README.md
```

---

## 🧑‍💻 Author

**Mahmoud Diaa**
