import os
from flask import Flask, render_template, request, redirect, url_for
import libsql
app = Flask(__name__)
DB_URL = os.getenv("TURSO_DATABASE_URL", "libsql://base-de-datos-elias-janeta-janeta.aws-us-east-1.turso.io")
DB_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")
def conectar():
    if not DB_URL or not DB_TOKEN:
        raise RuntimeError("Falta TURSO_DATABASE_URL o TURSO_AUTH_TOKEN")
    return libsql.connect(database=DB_URL, auth_token=DB_TOKEN)
def crear_tabla():
    con = conectar()
    con.execute("""
        CREATE TABLE IF NOT EXISTS estudiantes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            medio REAL NOT NULL,
            fin REAL NOT NULL,
            asistencia REAL NOT NULL,
            promedio REAL NOT NULL,
            recuperacion REAL,
            nota_final REAL NOT NULL,
            resultado TEXT NOT NULL,
            estado TEXT NOT NULL
        )
    """)
    con.commit()
    con.close()
def calcular(medio, fin, asistencia, rec):
    prom = round((medio + fin) / 2, 2)
    if asistencia < 70:
        return prom, None, prom, "Reprueba por faltas", "Reprobado"
    if prom >= 7:
        return prom, None, prom, "Aprueba", "Aprobado"
    if prom < 5:
        return prom, None, prom, "Reprueba por notas", "Reprobado"
    if rec is None:
        return prom, None, prom, "Debe dar la prueba de recuperación", "Pendiente"
    rec = round(rec, 2)
    final = round((prom + rec) / 2, 2)
    if final >= 7:
        return prom, rec, final, "Aprueba con recuperación", "Aprobado"
    return prom, rec, final, "Reprueba con recuperación", "Reprobado"
@app.route("/", methods=["GET", "POST"])
def index():
    crear_tabla()
    error = None
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        rec_texto = request.form.get("recuperacion", "").strip()
        try:
            medio = float(request.form.get("medio_ciclo", ""))
            fin = float(request.form.get("fin_ciclo", ""))
            asistencia = float(request.form.get("asistencia", ""))
            rec = float(rec_texto) if rec_texto else None
        except ValueError:
            error = "Revisa los números ingresados."
            medio = fin = asistencia = rec = None
        if not error and not nombre:
            error = "Escribe el nombre del estudiante."
        elif not error:
            if not (0 <= medio <= 10 and 0 <= fin <= 10):
                error = "Las notas van de 0 a 10."
            elif not (0 <= asistencia <= 100):
                error = "La asistencia va de 0 a 100."
            elif rec is not None and not (0 <= rec <= 10):
                error = "La recuperación va de 0 a 10."
            else:
                prom, rec_guardada, final, resultado, estado = calcular(medio, fin, asistencia, rec)
                if estado == "Pendiente":
                    error = f"Promedio {prom:.2f}: falta la nota de recuperación."
                else:
                    con = conectar()
                    con.execute("""
                        INSERT INTO estudiantes
                        (nombre, medio, fin, asistencia, promedio, recuperacion, nota_final, resultado, estado)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (nombre, medio, fin, asistencia, prom, rec_guardada, final, resultado, estado))
                    con.commit()
                    con.close()
                    return redirect(url_for("index"))
    con = conectar()
    filas = con.execute("""
        SELECT id, nombre, medio, fin, asistencia, promedio, recuperacion, nota_final, resultado, estado
        FROM estudiantes
        ORDER BY id DESC
    """).fetchall()
    con.close()
    total = len(filas)
    aprobados = sum(1 for f in filas if f[9] == "Aprobado")
    reprobados = sum(1 for f in filas if f[9] == "Reprobado")
    return render_template(
        "index.html",
        estudiantes=filas,
        total_estudiantes=total,
        aprobados=aprobados,
        reprobados=reprobados,
        error=error,
    )
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
