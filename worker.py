import pika
import time
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////app/todo.db"
db = SQLAlchemy(app)

class Todo(db.Model):
  sno = db.Column(db.Integer, primary_key=True)
  title = db.Column(db.String(200))
  desc = db.Column(db.String(500))
  date_created = db.Column(db.DateTime, default=datetime.utcnow)

# 🔹 Create DB & table
with app.app_context():
  db.create_all()
  print("✅ Database & tables ready")

def connect_rabbitmq():
  while True:
    try:
      connection = pika.BlockingConnection(
          pika.ConnectionParameters(host='rabbitmq')
      )
      print("✅ Connected to RabbitMQ")
      return connection
    except pika.exceptions.AMQPConnectionError:
      print("⏳ RabbitMQ not ready, retrying in 5 seconds...")
      time.sleep(5)

def callback(ch, method, properties, body):
  title, desc = body.decode().split("|")

  with app.app_context():
    todo = Todo(title=title, desc=desc)
    db.session.add(todo)
    db.session.commit()

  print("✅ Saved:", title)

connection = connect_rabbitmq()
channel = connection.channel()
channel.queue_declare(queue='todo_queue')

channel.basic_consume(
  queue='todo_queue',
  on_message_callback=callback,
  auto_ack=True
)

print("👂 Worker listening for messages...")
channel.start_consuming()