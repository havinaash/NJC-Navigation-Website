from flask import Flask, render_template, request, url_for, redirect, session, flash
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.config['SECRET_KEY'] = '28ba62b6db8c10565b1f03c75f735f096'
Session(app)
User = None

basedir = os.path.abspath(os.path.dirname(__file__))

db_path = os.path.join(basedir, 'database.db')

con = sqlite3.connect(db_path)
cur = con.cursor()
create_landmark_table = '''
CREATE TABLE IF NOT EXISTS LandmarkTable (
    LandmarkID PRIMARY KEY AUTOINCREMENT NOT NULL,
    Landmark TEXT,
    ImageURL TEXT,
    Description TEXT,
    Level INTEGER
);
'''
create_relations_table = '''
CREATE TABLE IF NOT EXISTS RelationsTable (
    MainLandmarkID PRIMARY KEY AUTOINCREMENT NOT NULL,
    MainLandmark TEXT,
    SecondLandmark TEXT,
    Direction TEXT,
    FOREIGN KEY("MainLandmark") References "LandmarkTable"("Landmark"),
    FOREIGN KEY("SecondLandmark") References "LandmarkTable"("Landmark")
);
'''
create_user_table = '''
CREATE TABLE IF NOT EXISTS UserTable (
    UserID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    Username TEXT,
    Password TEXT,
    Email TEXT,
    Avatar TEXT
);
'''
cur.execute(create_landmark_table)
cur.execute(create_relations_table)
cur.execute(create_user_table)
con.commit()
con.close()

@app.route('/', methods=['POST', 'GET'])
def main():
    return render_template("main.html")

@app.route('/index', methods=['POST', 'GET'])
def index():
    try:
        con = sqlite3.connect(db_path)
        sql = '''
    SELECT * FROM LandmarkTable
    ORDER BY Landmark;
    '''
        cur = con.execute(sql)
        session["data"] = cur.fetchall()
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    #if form is submitted
    if request.method == "POST":
        session["landmark"] = request.form.get("landmark")
        return redirect(url_for('navigate', landmark_name=session["landmark"]))
    con.close()
    return render_template("index.html", my_list = session["data"], User=User)

@app.route('/guide', methods=['POST', 'GET'])
def guide():
    return render_template("about.html", User=User)

@app.route('/<landmark_name>', methods=['POST', 'GET'])
def navigate(landmark_name):
    try:
        con = sqlite3.connect(db_path)
        landmark_name = session["landmark"]
        params = (landmark_name, )
        sql = f'''
        SELECT * FROM LandmarkTable
        WHERE Landmark = ?
        '''
        cur = con.execute(sql, params)
        landmark_data = cur.fetchall()

        sql_side = f'''
        SELECT * FROM RelationsTable
        WHERE MainLandmark = ? AND Direction = "Side"
        '''
        cur_side = con.execute(sql_side, params)
        side_landmark = cur_side.fetchall()

        sql_upstairs = f'''
        SELECT * FROM RelationsTable
        WHERE MainLandmark = ? AND Direction = "Upstairs"
        '''
        cur_upstairs = con.execute(sql_upstairs, params)
        upstairs_landmark = cur_upstairs.fetchall()

        sql_downstairs = f'''
        SELECT * FROM RelationsTable
        WHERE MainLandmark = ? AND Direction = "Downstairs"
        '''
        cur_downstairs = con.execute(sql_downstairs, params)
        downstairs_landmark = cur_downstairs.fetchall()

        if request.method == "POST":
            session["landmark"] = request.form.get("landmark")
            return redirect(url_for('navigate', landmark_name=session["landmark"]))
        
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    
    con.close()
    return render_template("print.html", landmark_name = landmark_name, my_list = landmark_data, side_landmark=side_landmark,
                           upstairs_landmark=upstairs_landmark, downstairs_landmark=downstairs_landmark, User=User)

@app.route('/login', methods=['POST', 'GET'])
def login():
    try:
        con = sqlite3.connect(db_path)
        if request.method == "POST":
            username = request.form.get("user")
            password = request.form.get("pass")
            

            sql = 'SELECT Password FROM UserTable WHERE Username = ?'
            cur = con.execute(sql, (username,))
            data = cur.fetchone()

            con.close()

            if data:
                stored_hashed_password = data[0]


                if check_password_hash(stored_hashed_password, password):
                    global User
                    User = username
                    return redirect("/index")
                else:
                    session["ex"] = "Invalid username or password."
            else:
                session["ex"] = "Invalid username or password."
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    
    return render_template("login.html")

@app.route('/signup', methods=['POST', 'GET'])
def signup():
    try:
        con = sqlite3.connect(db_path)
        if request.method == "POST":
            email = request.form.get("email")
            username = request.form.get("user")
            password = request.form.get("pass")
            password2 = request.form.get("pass2")
            if password == password2:
                hashed_password = generate_password_hash(password)
                sql = '''
                INSERT INTO UserTable(Username, Password, Email, Avatar)
                VALUES(?, ?, ?, "avatar.png")
                '''
                params = (username, hashed_password, email)
                con.execute(sql, params)
                con.commit()
                return redirect("/login")
            else:
                session["ex"] = "Passwords do not match!"
                return redirect(url_for('error'))
        con.close()
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    return render_template('signup.html', User=User)

@app.route('/edit', methods=['POST', 'GET'])
def change():
    if request.method == "POST":
        option = request.form.get("option".lower())
        if option == "add_landmarks":
            return redirect("/add_landmarks")
        elif option == "add_relations":
            return redirect("/add_relations")
        elif option == "remove":
            return redirect("/remove")
    return render_template("edit.html", User=User)

@app.route('/add_landmarks', methods=['POST', 'GET'])
def add_landmarks():
    try:
        con = sqlite3.connect(db_path)
        countsql = '''SELECT COUNT(Landmark) FROM LandmarkTable;'''
        curcount = con.execute(countsql)
        count = curcount.fetchone()[0]
        
        if request.method == "POST":
            landmark = request.form.get("landmark")
            image_url = request.files.get("image_url")
            description = request.form.get("description")
            level = request.form.get("level")
            
            image_filename = None
            if image_url and image_url.filename != '':
                image_filename = image_url.filename
                image_url.save(f'static/images/{image_filename}')
            
            sql = '''
            INSERT INTO LandmarkTable(Landmark, ImageURL, Description, Level)
            VALUES (?, ?, ?, ?)
            '''
            params = (landmark, image_filename, description, level)
            con.execute(sql, params)
            con.commit()
            curcount2 = con.execute(countsql)
            count2 = curcount2.fetchone()[0]
            if count2 - count == 1:
                pass
            else:
                session["ex"] = "Failed to add landmark."
                return redirect(url_for('error'))
            return redirect(url_for('add_landmarks'))
    
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    
    finally:
        con.close()

    return render_template("add_landmarks.html", User=User)

@app.route('/add_relations', methods=['POST', 'GET'])
def add_relations():
    try:
        con = sqlite3.connect(db_path)
        sql = '''
        SELECT Landmark FROM LandmarkTable
        '''
        cur = con.execute(sql)
        data = cur.fetchall()
        if request.method == "POST":
            landmark = request.form.get("landmark")
            relations = request.form.get("relations")
            direction = request.form.get("direction")
            sql = '''
            INSERT INTO RelationsTable
            VALUES(?,?,?)
            '''
            params = (landmark, relations, direction)
            con.execute(sql, params)
            con.commit()
    except Exception as ex:
        session["ex"] = ex
        return redirect(url_for('error'))

    con.close()
    return render_template("add_relations.html", User=User, loc_list = data)

@app.route('/remove', methods=['POST', 'GET'])
def remove():
    try:
        con = sqlite3.connect(db_path)
        sql = '''SELECT Landmark FROM LandmarkTable'''
        cur = con.execute(sql)
        data = cur.fetchall()
        
        countsql = '''SELECT COUNT(Landmark) FROM LandmarkTable'''
        curcount = con.execute(countsql)
        count = curcount.fetchone()[0]
        
        if request.method == "POST":
            landmarks = request.form.getlist("landmark")
            
            if landmarks:
                for landmark in landmarks:
                    sql1 = '''DELETE FROM LandmarkTable WHERE Landmark = ?'''
                    con.execute(sql1, (landmark,))
                    
                    sql2 = '''
                    DELETE FROM RelationsTable
                    WHERE MainLandmark = ? OR SecondLandmark = ?
                    '''
                    con.execute(sql2, (landmark, landmark))
                
                con.commit()

                curcount2 = con.execute(countsql)
                count2 = curcount2.fetchone()[0]

                if count - count2 == len(landmarks):
                    pass
                else:
                    session["ex"] = "Landmark removal may not have been fully successful."
                    return redirect(url_for('error'))
            else:
                session["ex"] = "No landmarks selected for removal."
                return redirect(url_for('error'))

            return redirect(url_for('remove'))
    
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    
    finally:
        con.close()

    return render_template("remove.html", User=User, loc_list=data)

@app.route('/logout', methods=['POST', 'GET'])
def logout():
    global User
    User = None
    return redirect("/")

@app.route('/search', methods=['POST', 'GET'])
def search():
    try:
        con = sqlite3.connect(db_path)
        if request.method == "POST":
            find = request.form.get("find")
            con = sqlite3.connect(db_path)
            sql = f'''
            SELECT * FROM LandmarkTable
            WHERE Landmark LIKE "%{find}%"
            '''
            cur = con.execute(sql)
            data = cur.fetchall()
            con.close()
            session["search"] = data
            return redirect("/search/result")
    except Exception as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    return render_template("search.html", User = User)

@app.route('/search/result', methods=['POST', 'GET'])
def search_result():
    if request.method == "POST":
        session["landmark"] = request.form.get("landmark")
        return redirect(url_for('navigate', landmark_name=session["landmark"]))
    return render_template("result.html", User=User, find=session["search"])

@app.route('/<User>_profile', methods=['POST', 'GET'])
def profile(User):
    try:
        con = sqlite3.connect(db_path)
        sql = '''
        SELECT * FROM UserTable
        WHERE Username = ?
        '''
        params = (User, )
        cur = con.execute(sql, params)
        data = cur.fetchall()
    except sqlite3.DatabaseError as ex:
        session["ex"] = ex
        return redirect(url_for('error'))
    con.close()
    return render_template("profile.html", my_user = data, User=User)

@app.route('/error', methods=['POST', 'GET'])
def error():
    return render_template("error.html", User=User, ex=session["ex"])

if __name__ == '__main__':
    app.run(debug=True)