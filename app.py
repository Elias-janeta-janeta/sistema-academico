from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

estudiantes = []


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        carrera = request.form.get("carrera", "").strip()
        if nombre and carrera:
            estudiantes.append({"nombre": nombre, "carrera": carrera})
        return redirect(url_for("index"))

    return render_template("index.html", estudiantes=estudiantes)
