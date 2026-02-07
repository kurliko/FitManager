import psycopg2
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'key221133' 

# Kofiguracja bazy danych
DB_CONFIG = {
    'host': 'localhost',
    'database': 'silownia_db',
    'user': 'filip',
    'password': 'filip123',
    'port': '5432'
}

# Lista tabel
DOSTEPNE_TABELE = [
    'klienci', 
    'umowy', 
    'rodzaje_karnetow', 
    'lokalizacje', 
    'egzemplarze', 
    'katalog_sprzetu', 
    'konserwacja'
]

# Lista raportów
DOSTEPNE_RAPORTY = [
    'raport_dochodowe_karnety',
    'raport_finansowy', 
    'raport_awarie', 
    'raport_klienci_karnety', 
    'raport_bestsellery'
]

# Konfiguracja prostych formularzy
FORMULARZE_CONFIG = {
    'lokalizacje': {
        'tytul': 'Dodaj nową lokalizację',
        'pola': ['miasto', 'adres', 'telefon']
    },
    'katalog_sprzetu': {
        'tytul': 'Dodaj nowy model sprzętu',
        'pola': ['nazwa_modelu', 'producent', 'opis_techniczny']
    }
}

def get_db_connection():
    conn = psycopg2.connect(**DB_CONFIG)
    return conn


# Strona glowna
@app.route('/')
def index():
    return render_template('index.html')



# Widok tabeli, edycja/przeglad
@app.route('/tabela/<nazwa_tabeli>')
def pokaz_tabele(nazwa_tabeli):
    if nazwa_tabeli not in DOSTEPNE_TABELE:
        return "Brak dostępu lub tabela nie istnieje."

    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute(f'SELECT * FROM {nazwa_tabeli};')
        data = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
        
        return render_template('tabela.html', 
                             nazwa_tabeli=nazwa_tabeli, 
                             columns=columns, 
                             data=data)
    except Exception as e:
        return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
    finally:
        cur.close()
        conn.close()



# Widok raportu
@app.route('/raport/<nazwa_raportu>')
def pokaz_raport(nazwa_raportu):
    if nazwa_raportu not in DOSTEPNE_RAPORTY:
        return "Brak dostępu do raportu."

    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute(f"SELECT * FROM {nazwa_raportu}")
        data = cur.fetchall()
        cols = [desc[0] for desc in cur.description]
        
        # Używamy szablonu tabela.html, ale wyświetli on dane z raportu
        return render_template('tabela.html', 
                             nazwa_tabeli=nazwa_raportu, 
                             columns=cols, 
                             data=data)
    except Exception as e:
        return render_template('blad.html', komunikat=f"Błąd podczas generowania raportu: {e}")
    finally:
        cur.close()
        conn.close()



# Formularze dodawania
@app.route('/dodaj_klienta', methods=['GET', 'POST'])
def dodaj_klienta():
    # Tylko dla admina
    if session.get('rola') != 'admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        imie = request.form['imie']
        nazwisko = request.form['nazwisko']
        email = request.form['email']
        
        conn = get_db_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO klienci (imie, nazwisko, email, data_rejestracji) VALUES (%s, %s, %s, CURRENT_DATE)",
                (imie, nazwisko, email)
            )
            conn.commit()
            return redirect(url_for('pokaz_tabele', nazwa_tabeli='klienci'))
        except Exception as e:
            return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
        finally:
            cur.close()
            conn.close()
    return render_template('dodaj_klienta.html')



# Dodawanie umowy
@app.route('/dodaj_umowe', methods=['GET', 'POST'])
def dodaj_umowe():
    # Tylko dla admina
    if session.get('rola') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        id_klienta = request.form['id_klienta']
        data_zakupu_str = request.form['data_zakupu']
        
        # Walidacja aktywnej umowy 
        cur.execute("SELECT data_wygasniecia FROM umowy WHERE id_klienta=%s AND data_wygasniecia >= %s", (id_klienta, data_zakupu_str))
        if cur.fetchone(): 
            return render_template('blad.html', komunikat="Ten klient posiada już aktywną umowę w wybranym okresie!")

        id_lokalizacji = request.form['id_lokalizacji']
        typ_znizki = request.form['typ_znizki']
        okres_baza = request.form['okres_baza']
        is_promo = 'is_promo' in request.form

        cur.execute("SELECT miasto FROM lokalizacje WHERE id_lokalizacji = %s", (id_lokalizacji,))
        nazwa_lokalizacji = cur.fetchone()[0]

        # Kalkulacja ceny karnetu
        cennik = {'7': 50, '30': 150, '90': 360, '365': 1000}
        cena_bazowa = cennik.get(okres_baza, 150)
        
        mnoznik = 1.0
        if typ_znizki in ['student', 'senior']: mnoznik -= 0.20
        if 'OPEN' in nazwa_lokalizacji.upper() or 'WSZYSTKIE' in nazwa_lokalizacji.upper(): mnoznik += 0.20
        if is_promo: mnoznik -= 0.15

        cena_koncowa = round(cena_bazowa * mnoznik, 2)
        nazwa_gen = f"Karnet {okres_baza}dni {typ_znizki.capitalize()} - {nazwa_lokalizacji}"
        if is_promo: nazwa_gen += " [PROMO]"

        try:
            cur.execute("""
                SELECT id_karnetu FROM rodzaje_karnetow 
                WHERE nazwa_karnetu = %s AND cena = %s AND id_lokalizacji = %s
            """, (nazwa_gen, cena_koncowa, id_lokalizacji))
            
            istniejacy = cur.fetchone()
            
            if istniejacy:
                id_karnetu = istniejacy[0]
            else:
                if is_promo:
                    # Zamiast tworzyć zmienną msg z HTMLem, używamy szablonu:
                    tresc_bledu = f"Karnet <b>{nazwa_gen}</b> (Cena: {cena_koncowa} zł) nie istnieje.<br>Promocje muszą być najpierw zdefiniowane w Cenniku."
                    return render_template('blad.html', komunikat=tresc_bledu)
                else:
                    # Karnet bez promocji tworzymy normalnie
                    cur.execute("""
                        INSERT INTO rodzaje_karnetow (nazwa_karnetu, cena, okres_dni, id_lokalizacji, limit_sprzedazy, czy_samoodnawialny)
                        VALUES (%s, %s, %s, %s, %s, false) RETURNING id_karnetu
                    """, (nazwa_gen, cena_koncowa, int(okres_baza), id_lokalizacji, None))
                    id_karnetu = cur.fetchone()[0]
                    conn.commit()

            # Sprzedaż, insert umowy
            data_zakupu = datetime.strptime(data_zakupu_str, '%Y-%m-%d')
            data_koniec = data_zakupu + timedelta(days=int(okres_baza))

            cur.execute("""
                INSERT INTO umowy (id_klienta, id_karnetu, data_zakupu, data_wygasniecia) 
                VALUES (%s, %s, %s, %s)
            """, (id_klienta, id_karnetu, data_zakupu, data_koniec))
            
            conn.commit()
            return redirect(url_for('pokaz_tabele', nazwa_tabeli='umowy'))
            
        except Exception as e:
            return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
        finally:
            cur.close()
            conn.close()

    cur.execute("SELECT id_klienta, imie, nazwisko FROM klienci ORDER BY nazwisko;")
    klienci = cur.fetchall()
    cur.execute("SELECT id_lokalizacji, miasto FROM lokalizacje ORDER BY miasto;")
    lokalizacje = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('dodaj_umowe.html', klienci=klienci, lokalizacje=lokalizacje)


# Uniwersalny formularz z dodawaniem dla prostych tabel
@app.route('/dodaj_rekord/<nazwa_tabeli>', methods=['GET', 'POST'])
def dodaj_rekord(nazwa_tabeli):
    # Tylko dla admina
    if session.get('rola') != 'admin':
        return redirect(url_for('login'))
    if nazwa_tabeli not in FORMULARZE_CONFIG:
        return "Brak formularza."
    
    config = FORMULARZE_CONFIG[nazwa_tabeli]
    lista_pol = config['pola']

    if request.method == 'POST':
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            wartosci = [request.form[pole] for pole in lista_pol]
            
            kolumny_str = ", ".join(lista_pol) 
            placeholders = ", ".join(["%s"] * len(lista_pol)) 
            
            sql = f"INSERT INTO {nazwa_tabeli} ({kolumny_str}) VALUES ({placeholders})"
            cur.execute(sql, wartosci)
            conn.commit()
            return redirect(url_for('pokaz_tabele', nazwa_tabeli=nazwa_tabeli))
        except Exception as e:
            return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
        finally:
            cur.close()
            conn.close()

    return render_template('dodaj_uniwersalny.html', tabela=nazwa_tabeli, tytul=config['tytul'], pola=lista_pol)



# Dodawanie karnetu
@app.route('/dodaj_karnet', methods=['GET', 'POST'])
def dodaj_karnet():
    # Tylko dla admina
    if session.get('rola') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        id_lokalizacji = request.form['id_lokalizacji']
        typ_znizki = request.form['typ_znizki']
        okres_baza = request.form['okres_baza']
        limit_input = request.form.get('limit_sprzedazy')
        is_promo = 'is_promo' in request.form  # Czy zaznaczono promocję?
        
        # Logika limitu
        limit_sprzedazy = int(limit_input) if limit_input and limit_input.strip() else None

        # Pobieramy nazwę miasta
        cur.execute("SELECT miasto FROM lokalizacje WHERE id_lokalizacji = %s", (id_lokalizacji,))
        nazwa_lokalizacji = cur.fetchone()[0]

        # Logika ceny 
        cennik = {'7': 50, '30': 150, '90': 360, '365': 1000}
        cena_bazowa = cennik.get(okres_baza, 150)
        
        mnoznik = 1.0
        if typ_znizki in ['student', 'senior']: mnoznik -= 0.20
        if 'OPEN' in nazwa_lokalizacji.upper() or 'WSZYSTKIE' in nazwa_lokalizacji.upper(): mnoznik += 0.20
        if is_promo: mnoznik -= 0.15  # Zniżka w definicji

        cena_koncowa = round(cena_bazowa * mnoznik, 2)
        nazwa_gen = f"Karnet {okres_baza}dni {typ_znizki.capitalize()} - {nazwa_lokalizacji}"
        
        if is_promo:
            nazwa_gen += " [PROMO]"

        try:
            # Sprawdzamy czy istnieje
            cur.execute("SELECT id_karnetu FROM rodzaje_karnetow WHERE nazwa_karnetu = %s AND cena = %s", (nazwa_gen, cena_koncowa))
            if cur.fetchone():
                return f"<div class='alert alert-warning text-center mt-5'><h3> Taki karnet już istnieje!</h3><a href='/tabela/rodzaje_karnetow'>Wróć</a></div>"
            else:
                cur.execute("""
                    INSERT INTO rodzaje_karnetow (nazwa_karnetu, cena, okres_dni, id_lokalizacji, limit_sprzedazy, czy_samoodnawialny)
                    VALUES (%s, %s, %s, %s, %s, false)
                """, (nazwa_gen, cena_koncowa, int(okres_baza), id_lokalizacji, limit_sprzedazy))
                conn.commit()
                return redirect(url_for('pokaz_tabele', nazwa_tabeli='rodzaje_karnetow'))
        except Exception as e:
            return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
        finally:
            cur.close()
            conn.close()

    cur.execute("SELECT id_lokalizacji, miasto FROM lokalizacje ORDER BY miasto;")
    lokalizacje = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('dodaj_karnet.html', lokalizacje=lokalizacje)



# Dodawanie egzeplarza sprzetu
@app.route('/dodaj_egzemplarz', methods=['GET', 'POST'])
def dodaj_egzemplarz():
    # Tylko dla admina
    if session.get('rola') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        try:
            cur.execute("""
                INSERT INTO egzemplarze (id_modelu, id_lokalizacji, numer_seryjny, data_zakupu, status_sprzetu)
                VALUES (%s, %s, %s, %s, %s)
            """, (request.form['id_modelu'], request.form['id_lokalizacji'], request.form['numer_seryjny'], request.form['data_zakupu'], request.form['status_sprzetu']))
            conn.commit()
            return redirect(url_for('pokaz_tabele', nazwa_tabeli='egzemplarze'))
        except Exception as e:
            return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
        finally:
            cur.close()
            conn.close()

    cur.execute("SELECT id_modelu, nazwa_modelu FROM katalog_sprzetu ORDER BY nazwa_modelu")
    modele = cur.fetchall()
    cur.execute("SELECT id_lokalizacji, miasto FROM lokalizacje ORDER BY miasto")
    lokalizacje = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('dodaj_egzemplarz.html', modele=modele, lokalizacje=lokalizacje)



# Dodawanie konserwacji sprzetu
@app.route('/dodaj_konserwacje', methods=['GET', 'POST'])
def dodaj_konserwacje():
    # Tylko dla admina
    if session.get('rola') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        try:
            cur.execute("""
                INSERT INTO konserwacja (id_egzemplarza, data_zgloszenia, opis_usterki, koszt_naprawy)
                VALUES (%s, %s, %s, %s)
            """, (request.form['id_egzemplarza'], request.form['data_zgloszenia'], request.form['opis_usterki'], request.form['koszt_naprawy']))
            conn.commit()
            return redirect(url_for('pokaz_tabele', nazwa_tabeli='konserwacja'))
        except Exception as e:
            return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
        finally:
            cur.close()
            conn.close()

    cur.execute("""
        SELECT e.id_egzemplarza, k.nazwa_modelu, l.miasto, e.numer_seryjny
        FROM egzemplarze e
        JOIN katalog_sprzetu k ON e.id_modelu = k.id_modelu
        JOIN lokalizacje l ON e.id_lokalizacji = l.id_lokalizacji
        ORDER BY l.miasto, k.nazwa_modelu
    """)
    egzemplarze = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('dodaj_konserwacje.html', egzemplarze=egzemplarze)



# Admin setup
@app.route('/admin_setup')
def admin_setup():
    conn = get_db_connection()
    cur = conn.cursor()
    hashed_password = generate_password_hash('admin123')
    try:
        cur.execute("INSERT INTO uzytkownicy (login, haslo_hash, rola) VALUES (%s, %s, %s)",
                    ('admin', hashed_password, 'admin'))
        conn.commit()
        return "Admin dodany! Login: admin, Hasło: admin123"
    except Exception as e:
        return render_template('blad.html', komunikat=f"Błąd bazy danych: {e}")
    finally:
        cur.close()
        conn.close()


# Logowanie
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_user = request.form['login']
        haslo_user = request.form['haslo']
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM uzytkownicy WHERE login = %s", (login_user,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        
        if user and check_password_hash(user[2], haslo_user):
            session['logged_in'] = True
            session['user_id'] = user[0]
            session['rola'] = user[3]
            return redirect(url_for('index'))
        else:
            return "Błędny login lub hasło! <a href='/login'>Spróbuj ponownie</a>"
            
    return render_template('login.html')


# Wylogowanie
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)