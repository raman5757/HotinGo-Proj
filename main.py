from datetime import datetime
import hashlib
from bson.objectid import ObjectId
from flask import *
from mongo import MongoDBHelper
from flask import render_template, request, redirect
from werkzeug.utils import secure_filename
import os


web_app = Flask("HotelHub")
db = MongoDBHelper(collection="Rooms")
reservation_db = MongoDBHelper(collection="Reservations")



@web_app.route("/home")
def index():

    # Fetch counts of vacant and reserved rooms
    vacant_count = db.count({'status': 'vacant'})
    reserved_count = db.count({'status': 'reserved'})

    # Fetch the count of reservations with meal preference "Yes" and "No"
    yes_count = reservation_db.count({'meal_preference': 'yes'})
    no_count = reservation_db.count({'meal_preference': 'no'})

    return render_template('home.html', vacant_count=vacant_count, reserved_count=reserved_count , yes_count=yes_count,no_count=no_count)

@web_app.route("/")
def login():
    return render_template('login.html')

@web_app.route("/register")
def register():
    return render_template('register.html')

@web_app.route("/feedback")
def feedback():
    return render_template('feedback.html')

@web_app.route("/about")
def about():
    return render_template('about.html')

@web_app.route("/gallery")
def gallery():
    return render_template('gallery.html')

@web_app.route("/reservation")
def reservation():
    # Fetch available rooms for selection
    rooms = db.fetch({'status': 'vacant'})
    return render_template('add_reservation.html', available_rooms=rooms)

@web_app.route("/register-person", methods=['POST'])
def register_person():
    person_data = {
        'name': request.form['name'],
        'email': request.form['email'],
        'phone_number': request.form['phone_number'],
        'address': request.form['address'],
        'password': hashlib.sha256(request.form['password'].encode('utf-8')).hexdigest(),
        'createdon': datetime.today()
    }
    print(person_data)
    db = MongoDBHelper(collection="HotelHub")
    # Update MongoDB Helper insert function, to return result here
    result = db.insert(person_data)

    # Test the same
    person_id = result.inserted_id
    session['person_id'] = str(person_id)
    session['person_name'] = person_data['name']
    session['person_email'] = person_data['email']
    return render_template('home.html')

@web_app.route("/login-person", methods=['POST'])
def login_person():
    person_data = {
        'email': request.form['email'],
        'password': hashlib.sha256(request.form['password'].encode('utf-8')).hexdigest(),
    }
    db = MongoDBHelper(collection="HotelHub")
    documents = db.fetch(person_data)

    if len(documents) == 1:
        user = documents[0]  # Fetch the user data
        session['person_id'] = str(user['_id'])
        session['person_email'] = user['email']
        session['person_name'] = user['name']
        return render_template('profile.html', user=user)  # Pass the user data to the template
    else:
        return render_template('errors.html', message="Invalid Login!!! Login Again??")


@web_app.route("/add-rooms", methods=['GET', 'POST'])
def add_room():
    if request.method == 'POST':
        room_data = {
            'room_number': request.form['room_number'],
            'room_type': request.form['room_type'],
            'floor': request.form['floor'],
            'price': request.form['price'],
            'status': 'vacant'
        }

        db = MongoDBHelper(collection="Rooms")
        result = db.insert(room_data)

        if result:
            flash('Room added successfully', 'success')
        else:
            flash('Failed to add room. Please try again.', 'danger')

    return render_template('add_room.html')

@web_app.route("/view-rooms")
def view_rooms():

    reservation_db = MongoDBHelper(collection="Reservations")

    db = MongoDBHelper(collection="Rooms")
    rooms = db.fetch()


    reserved_rooms = [reservation['room_number'] for reservation in reservation_db.fetch()]

    vacant_count = sum(1 for room in rooms if room['status'] == 'vacant')
    reserved_count = sum(1 for room in rooms if room['status'] == 'reserved')


    for room in rooms:
        if room['room_number'] in reserved_rooms:
            room['status'] = 'reserved'

    return render_template('view_rooms.html', rooms=rooms, vacant_count=vacant_count, reserved_count=reserved_count)


@web_app.route("/update-room/<room_id>", methods=['GET', 'POST'])
def update_room(room_id):
    # Fetch the existing room data
    existing_room = db.fetch({'_id': ObjectId(room_id)})

    if request.method == 'POST':
        # Update the room data
        updated_data = {
            'room_number': request.form['room_number'],
            'room_type': request.form['room_type'],
            'floor': request.form['floor'],
            'price': request.form['price']
        }
        db.update(updated_data, {'_id': ObjectId(room_id)})

        # Redirect to the view-rooms page after updating
        return redirect("/view-rooms")

    # Render the update form with existing room data for editing
    return render_template('update_room.html', room=existing_room[0] if existing_room else None)


@web_app.route("/delete-room/<room_id>", methods=['POST'])
def delete_room(room_id):
    db.delete({'_id': ObjectId(room_id)})
    return redirect("/view-rooms")

# Define a function to generate a random alphanumeric string for guest ID
def generate_guest_id():
    # You can implement your own logic here to generate a unique guest ID
    # For example, you can use a combination of current timestamp and a random number
    guest_id = datetime.now().strftime("%Y%m%d%H%M%S")  # Example: 20220310123456
    return int(guest_id)

UPLOAD_FOLDER = 'uploads'  # Create a folder named 'uploads' in your project directory to store uploaded files
web_app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


@web_app.route("/add-reservation", methods=['GET', 'POST'])
def add_reservation():
    if request.method == 'POST':
        guest_id = generate_guest_id()
        name = request.form['name']
        phone_number = request.form['phone_number']
        email = request.form['email']
        room_number = request.form['room_number']
        check_in_date = datetime.strptime(request.form['check_in_date'], '%Y-%m-%dT%H:%M')
        check_out_date = datetime.strptime(request.form['check_out_date'], '%Y-%m-%dT%H:%M')
        meal_preference = request.form['meal_preference']
        reservation_date = datetime.now()  # Corrected line to store the current date and time
        aadhar_card = request.form['aadhar_card']

        # Define aadhar_proof_link with a default value
        aadhar_proof_link = None

        # Check if the selected room is vacant
        room = db.fetch({'room_number': room_number, 'status': 'vacant'})
        if room:
            # Update room status to reserved
            db.update({'status': 'reserved'}, {'room_number': room_number})

            # Handle file upload
            aadhar_proof_link = None  # Initialize the variable outside the conditional block

            if 'aadhar_proof' in request.files:
                aadhar_proof = request.files['aadhar_proof']
                if aadhar_proof.filename != '':
                    # Securely save the uploaded file
                    filename = secure_filename(aadhar_proof.filename)
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    aadhar_proof.save(file_path)
                    # Add the file path to the reservation data
                    aadhar_proof_link = request.host_url + file_path

            # Add reservation
            reservation_data = {
                'guest_id': guest_id,
                'name': name,
                'phone_number': phone_number,
                'email': email,
                'room_number': room_number,
                'check_in_date': check_in_date,
                'check_out_date': check_out_date,
                'meal_preference': meal_preference,
                'reservation_date': reservation_date,
                'aadhar_card': aadhar_card,
                'aadhar_proof': aadhar_proof_link  # Add the file path to the reservation data
            }

            reservation_db.insert(reservation_data)

            flash('Reservation added successfully', 'success')
            return redirect("/reservation")  # Redirect to reservation page or any other appropriate page
        else:
            flash('Selected room is not available', 'danger')
            return redirect("/add-reservation")

    # Fetch the count of reservations with meal preference "Yes" and "No"
    yes_count = reservation_db.count({'meal_preference': 'yes'})
    no_count = reservation_db.count({'meal_preference': 'no'})

    # Fetch available rooms for selection
    rooms = db.fetch({'status': 'vacant'})
    return render_template('add_reservation.html', available_rooms=rooms, yes_count=yes_count, no_count=no_count)


@web_app.route("/view-reservations")
def view_reservations():
    reservations = reservation_db.fetch()  # Fetch all reservations from the database
    return render_template('view_reservations.html', reservations=reservations)


@web_app.route("/delete-reservation/<reservation_id>", methods=['POST'])
def delete_reservation(reservation_id):
    # Find the reservation in the database by its ID
    reservation = reservation_db.fetch({'_id': ObjectId(reservation_id)}, limit=1)

    if reservation:
        # Get the room number from the reservation
        room_number = reservation[0]['room_number']

        # Update the room status to vacant
        db.update({'status': 'vacant'}, {'room_number': room_number})

        # Delete the reservation from the database
        reservation_db.delete({'_id': ObjectId(reservation_id)})

        flash('Reservation deleted successfully', 'success')
    else:
        flash('Reservation not found', 'danger')

    return redirect("/view-reservations")


@web_app.route("/update-reservation/<reservation_id>", methods=['GET', 'POST'])
def update_reservation(reservation_id):
    # Fetch available rooms for selection
    available_rooms = db.fetch({'status': 'vacant'})

    if request.method == 'POST':
        # Fetch reservation data
        reservation_data = {
            'name': request.form['name'],
            'phone_number': request.form['phone_number'],
            'email': request.form['email'],
            'room_number': request.form['room_number'],
            'check_in_date': datetime.strptime(request.form['check_in_date'], '%Y-%m-%dT%H:%M'),
            'check_out_date': datetime.strptime(request.form['check_out_date'], '%Y-%m-%dT%H:%M'),
            'meal_preference': request.form['meal_preference'],
            'aadhar_card': request.form['aadhar_card']
        }

        # Update reservation in the database
        reservation_db.update(reservation_data, {'_id': ObjectId(reservation_id)})

        flash('Reservation updated successfully', 'success')
        return redirect("/view-reservations")

    # Fetch the reservation to pre-fill the update form
    reservation = reservation_db.fetch({'_id': ObjectId(reservation_id)})
    return render_template('update_reservation.html', reservation=reservation[0] if reservation else None,
                           available_rooms=available_rooms)


@web_app.template_filter('datetimeformat')
def datetimeformat(value, format='%Y-%m-%d %H:%M'):
    return value.strftime(format)

@web_app.route("/submit-feedback", methods=['POST'])
def submit_feedback():
    if request.method == 'POST':
        # Retrieve feedback data from the form
        user_name = request.form['user_name']
        email = request.form['email']
        feedback_text = request.form['feedback_text']

        # Create a dictionary to store feedback data
        feedback_data = {
            'user_name': user_name,
            'email': email,
            'feedback_text': feedback_text,
            'submitted_at': datetime.now()  # Capture the current timestamp
        }

        # Insert the feedback data into the database
        feedback_db = MongoDBHelper(collection="Feedback")
        feedback_db.insert(feedback_data)

        flash('Feedback submitted successfully', 'success')

        # Redirect to the feedback page or any other appropriate page
        return redirect("/feedback")

    # Handle GET request if any
    return render_template('feedback.html')

@web_app.route("/profile")
def profile():
    if 'person_id' in session:
        # Fetch user data from the database using the person_id stored in session
        db = MongoDBHelper(collection="HotelHub")
        user_data = db.fetch({'_id': ObjectId(session['person_id'])})
        if user_data:
            return render_template('profile.html', user=user_data[0])
        else:
            flash('User data not found', 'danger')
            return redirect("/login")  # Redirect to login if user data not found
    else:
        flash('Please login to view profile', 'danger')
        return redirect("/login")  # Redirect to login if user is not logged in


def main():
    web_app.secret_key = 'HotelHub-key-1'
    web_app.run(port=5086)

if __name__ == "__main__":
    main()
