# app.py
import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
import logging
import socket
from datetime import datetime

app = Flask(__name__)
app.secret_key = "weekend-task-manager"

# App version for Kubernetes
APP_VERSION = "canary-v2.0.0"
# Use below for blue-green testing
ENVIRONMENT = os.getenv('ENVIRONMENT', 'unknown')

# SQLite database file
DATABASE_FILE = 'weekend_tasks.db'

def get_db_connection():
    """Get SQLite database connection"""
    try:
        connection = sqlite3.connect(DATABASE_FILE)
        connection.row_factory = sqlite3.Row  # This makes rows behave like dictionaries
        return connection
    except sqlite3.Error as e:
        logging.error(f"DB connection error: {e}")
        return None

def init_db():
    """Initialize database with weekend_tasks table"""
    connection = get_db_connection()
    if not connection:
        logging.error("Could not establish database connection")
        return
    
    try:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS weekend_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event TEXT NOT NULL,
                day TEXT NOT NULL CHECK (day IN ('Friday', 'Saturday', 'Sunday')),
                start_time TEXT NOT NULL,
                description TEXT,
                additional_links TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.commit()
        logging.info("Database initialized successfully")
    except sqlite3.Error as e:
        logging.error(f"Error initializing database: {e}")
    finally:
        connection.close()

def dict_from_row(row):
    """Convert sqlite3.Row to dictionary"""
    return {key: row[key] for key in row.keys()}

# -- Main Dashboard --
@app.route("/")
def dashboard():
    """Display all weekend tasks"""
    connection = get_db_connection()
    if not connection:
        flash("Database connection error")
        return render_template("dashboard.html", tasks=[])
    
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT * FROM weekend_tasks 
            ORDER BY CASE 
                WHEN day = 'Friday' THEN 1
                WHEN day = 'Saturday' THEN 2
                WHEN day = 'Sunday' THEN 3
            END, start_time
        """)
        rows = cursor.fetchall()
        tasks = [dict_from_row(row) for row in rows]
        return render_template("dashboard.html", tasks=tasks)
    except sqlite3.Error as e:
        logging.error(f"Error fetching tasks: {e}")
        flash("Error loading tasks")
        return render_template("dashboard.html", tasks=[])
    finally:
        connection.close()

# -- Add Task --
@app.route("/add", methods=["GET", "POST"])
def add_task():
    """Add a new weekend task"""
    if request.method == "POST":
        # Get form data with validation
        event = request.form.get("event", "").strip()
        day = request.form.get("day", "").strip()
        start_time = request.form.get("start_time", "").strip()
        description = request.form.get("description", "").strip()
        additional_links = request.form.get("additional_links", "").strip()
        
        # Validate required fields
        if not event:
            flash("Event name is required")
            return render_template("add-task.html")
        
        if not day or day not in ['Friday', 'Saturday', 'Sunday']:
            flash("Please select a valid day (Friday, Saturday, or Sunday)")
            return render_template("add-task.html")
        
        if not start_time:
            flash("Start time is required")
            return render_template("add-task.html")
        
        connection = get_db_connection()
        if not connection:
            flash("Database connection error")
            return render_template("add-task.html")
        
        try:
            cursor = connection.cursor()
            cursor.execute("""
                INSERT INTO weekend_tasks (event, day, start_time, description, additional_links)
                VALUES (?, ?, ?, ?, ?)
            """, (event, day, start_time, description, additional_links))
            connection.commit()
            flash(f"Task '{event}' added successfully for {day}!")
            return redirect(url_for("dashboard"))
        except sqlite3.Error as e:
            logging.error(f"Error adding task: {e}")
            flash("Error adding task. Please try again.")
            return render_template("add-task.html")
        finally:
            connection.close()
    
    return render_template("add-task.html")

# -- API Endpoints --
@app.route("/api/tasks", methods=["GET"])
def api_get_tasks():
    """API endpoint to get all weekend tasks"""
    connection = get_db_connection()
    if not connection:
        return jsonify({"error": "Database connection error"}), 500
    
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT * FROM weekend_tasks 
            ORDER BY CASE 
                WHEN day = 'Friday' THEN 1
                WHEN day = 'Saturday' THEN 2
                WHEN day = 'Sunday' THEN 3
            END, start_time
        """)
        rows = cursor.fetchall()
        tasks = [dict_from_row(row) for row in rows]
        
        return jsonify({"tasks": tasks, "count": len(tasks)})
    except sqlite3.Error as e:
        logging.error(f"API error fetching tasks: {e}")
        return jsonify({"error": "Error fetching tasks"}), 500
    finally:
        connection.close()

@app.route("/api/tasks", methods=["POST"])
def api_create_task():
    """API endpoint to create a new weekend task"""
    data = request.get_json()
    
    # Basic validation
    if not data or not data.get('event') or not data.get('day') or not data.get('start_time'):
        return jsonify({"error": "Missing required fields: event, day, start_time"}), 400
    
    # Validate day
    if data['day'] not in ['Friday', 'Saturday', 'Sunday']:
        return jsonify({"error": "Invalid day. Must be Friday, Saturday, or Sunday"}), 400
    
    connection = get_db_connection()
    if not connection:
        return jsonify({"error": "Database connection error"}), 500
    
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO weekend_tasks (event, day, start_time, description, additional_links)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data['event'],
            data['day'],
            data['start_time'],
            data.get('description', ''),
            data.get('additional_links', '')
        ))
        connection.commit()
        
        # Get the created task
        task_id = cursor.lastrowid
        cursor.execute("SELECT * FROM weekend_tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        task = dict_from_row(row)
        
        return jsonify({"task": task, "message": "Task created successfully"}), 201
    except sqlite3.Error as e:
        logging.error(f"API error creating task: {e}")
        return jsonify({"error": "Error creating task"}), 500
    finally:
        connection.close()

# -- Health Check --
@app.route("/health")
def health_check():
    """Health check endpoint"""
    connection = get_db_connection()
    if not connection:
        return jsonify({"status": "unhealthy", "error": "Database connection failed"}), 503
    
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        return jsonify({"status": "healthy", "version": APP_VERSION, "database": "connected"})
    except sqlite3.Error as e:
        logging.error(f"Health check failed: {e}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 503
    finally:
        connection.close()

# -- Readiness Check for Kubernetes --
@app.route("/ready")
def readiness_check():
    """Readiness check endpoint for Kubernetes probes"""
    connection = get_db_connection()
    if not connection:
        return jsonify({"status": "not ready", "error": "Database not available"}), 503
    
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM weekend_tasks")
        task_count = cursor.fetchone()[0]
        return jsonify({
            "status": "ready", 
            "version": APP_VERSION,
            "database": "ready",
            "tasks_count": task_count
        }), 200
    except sqlite3.Error as e:
        logging.error(f"Readiness check failed: {e}")
        return jsonify({"status": "not ready", "error": str(e)}), 503
    finally:
        connection.close()

@app.route("/version")
def version():
    return jsonify({"app": "Weekend Task Manager", "version": APP_VERSION})

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Initialize the database when the app starts
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)