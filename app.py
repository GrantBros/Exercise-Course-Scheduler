from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///exercise.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Trainer(db.Model):
    __tablename__ = 'trainers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100),nullable=False)
    specialty = db.Column(db.String(100))

    sessions = db.relationship('Session', backref='trainer')

class Course(db.Model):
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100),nullable=False)
    description = db.Column(db.Text)

    sessions = db.relationship('Session', backref='course')

class Session(db.Model):
    __tablename__ = 'sessions'
    id = db.Column(db.Integer, primary_key=True)

    trainer_id = db.Column(db.Integer, db.ForeignKey('trainers.id'),nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'),nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, default=20)

class Enrollment(db.Model):
    __tablename__ = 'enrollments'

    id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100))
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'))

def seed_database():
            if Trainer.query.first():
                return

            john = Trainer(name = "John Smith", specialty = "Strength")
            sarah = Trainer(name="Sarah Davis",specialty="Yoga")
            mike = Trainer(name="Mike Johnson", specialty="Cardio")

            db.session.add_all([john,sarah,mike])

            yoga= Course(title="Morning Yoga", description = "Beginner friendly yoga")
            hiit = Course(title="HITT Blast",description="High Intensity Interval Training")
            spin = Course(title="Spin Class",description="Indoor cycling workout")
            pilates = Course(title="Pilates",description="Core strength and flexibility")

            db.session.add_all([yoga,hiit,spin,pilates])

            db.session.commit()

            sessions = [
                Session(
                    trainer_id=john.id,
                    course_id=hiit.id,
                    start_time=datetime(2026,7,15,9,0),
                    end_time=datetime(2026,7,15,10,0),
                    capacity=15),

                Session(
                    trainer_id=sarah.id,
                    course_id=yoga.id,
                    start_time=datetime(2026,7,15,13,0),
                    end_time=datetime(2026,7,15,14,0),
                    capacity=20),
                Session(
                    trainer_id=mike.id,
                    course_id=spin.id,
                    start_time=datetime(2026,7,16,10,0),
                    end_time=datetime(2026,7,16,11,0),
                capacity=10),
                Session(
                    trainer_id=sarah.id,
                    course_id=pilates.id,
                    start_time=datetime(2026,7,18,18,0),
                    end_time=datetime(2026,7,18,19,0),
                    capacity=12)
        ]

            db.session.add_all(sessions)
            db.session.commit()


@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/events')
def events():
    sessions = Session.query.all()

    event_list = []

    for session in sessions:
        event_list.append({'id': session.id,
                           'title': session.course.title,
                           'start': session.start_time.isoformat(),
                           'end': session.end_time.isoformat()
            })
    return jsonify(event_list)

@app.route('/api/trainers/<date>')
def get_trainers(date):
    sessions = Session.query.filter(db.func.date(Session.start_time) == date).all()

    trainers = []
    for session in sessions:
        trainer_exists = False
        for trainer in trainers:
            if trainer["id"] ==session.trainer.id:
                trainer_exists = True

        if not trainer_exists:
            trainers.append({
                "id": session.trainer.id,
                "name": session.trainer.name,
                "specialty": session.trainer.specialty,
                })
    return jsonify(trainers)

@app.route('/api/courses/<date>/<int:trainer_id>')
def get_courses(date,trainer_id):
    sessions = Session.query.filter(db.func.date(Session.start_time) == date,
    Session.trainer_id == trainer_id).all()

    courses = []
    for session in sessions:
        enrolled = Enrollment.query.filter_by(session_id=session.id).count()
        courses.append({
            "session_id": session.id,
            "title": session.course.title,
            "description": session.course.description,
            "trainer": session.trainer.name,
            "start": session.start_time.strftime("%I:%M %p"),
            "capacity": session.capacity,
            "remaining": session.capacity - enrolled
        })
    return jsonify(courses)

@app.route('/api/enroll',methods=['POST'])
def enroll():
    data = request.get_json()
    session_id = data['session_id']
    student_name = data['student_name']
    session = Session.query.get(session_id)
    if session is None:
        return jsonify({"success": False,
                        "message": "Session not found."}), 404
    enrolled = Enrollment.query.filter_by(session_id=session_id).count()
    if enrolled >= session.capacity:
        return jsonify({"success": False,
                        "message": "the Class is full."})
    enrollment = Enrollment(
        student_name=student_name,
        session_id=session_id,
    )
    db.session.add(enrollment)
    db.session.commit()
    return jsonify({"success": True,
                    "message": "Enrolled successfully."})

if __name__ == '__main__':

        with app.app_context():
            db.create_all()
            seed_database()

        app.run(debug=True)