import pika
from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////app/todo.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Todo(db.Model):
  sno = db.Column(db.Integer, primary_key=True)
  title = db.Column(db.String(200), nullable=False)
  desc = db.Column(db.String(500), nullable=False)
  date_created = db.Column(db.DateTime, default=datetime.utcnow)

  def __repr__(self) -> str:
    return f"{self.sno} - {self.title}"

# ✅ Create DB safely
with app.app_context():
    db.create_all()
    print("✅ Flask DB ready")

# RabbitMQ connection
def publish_message(title, desc):
  connection = pika.BlockingConnection(
      pika.ConnectionParameters(host='rabbitmq')
  )
  channel = connection.channel()
  channel.queue_declare(queue='todo_queue')

  message = f"{title}|{desc}"
  channel.basic_publish(exchange='', routing_key='todo_queue', body=message)
  connection.close()

@app.route('/', methods=['GET', 'POST'])
def hello_world():
  if request.method=='POST':
    title = request.form['title']
    desc = request.form['desc']
    publish_message(title, desc)   # send to queue
    # todo = Todo(title=title, desc=desc)
    # db.session.add(todo)
    # db.session.commit()
      
  allTodo = Todo.query.all() 
  return render_template('index.html', allTodo=allTodo)

@app.route('/show')
def products():
  allTodo = Todo.query.all()
  print(allTodo)
  return 'this is products page'

@app.route('/update/<int:sno>', methods=['GET', 'POST'])
def update(sno):
  if request.method=='POST':
    title = request.form['title']
    desc = request.form['desc']
    todo = Todo.query.filter_by(sno=sno).first()
    todo.title = title
    todo.desc = desc
    db.session.add(todo)
    db.session.commit()
    return redirect("/")
      
  todo = Todo.query.filter_by(sno=sno).first()
  return render_template('update.html', todo=todo)

@app.route('/delete/<int:sno>')
def delete(sno):
  todo = Todo.query.filter_by(sno=sno).first()
  db.session.delete(todo)
  db.session.commit()
  return redirect("/")

if __name__ == "__main__":
  app.run(host="0.0.0.0", port=8000, debug=True)
