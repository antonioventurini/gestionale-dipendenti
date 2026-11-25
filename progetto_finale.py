# Esercizio project work 

# Librerie
import csv

# Indirizzi
file_csv = "dipendenti.csv"

def nuovo_dipendete():
    nome = input("Inserisci il nome completo: \n>: ")
    cognome = input("Inserisci il cognome completo: \n>: ")
    reparto = input(f"Inserisci il nome del reparto di {nome} {cognome}\n>: ")
    stipendio = float(input(f"Inserisci lo stipendio di {nome} {cognome}\n>: "))

    dipendente = {"nome" : nome,
                  "cognome" : cognome,
                  "reparto" : reparto,
                  "stipendio" : stipendio}
    return dipendente

def ricerca_dipendete_per_cognome(file_csv):
    try:
        with open(file_csv, mode="r", newline="", encoding="utf-8") as f:
            dipendenti = list(csv.reader(f))
            cognome_da_cercare = input("Inserisci il tuo cognome completo: \n>: ")
            dipendente_assente = True
            for dipendente in dipendenti:
                cognome = dipendente["cognome"]
                if cognome_da_cercare == cognome:
                     print(dipendente, "\n")
                     dipendente_assente = False
            print(f"Non è presente nessun dipendete con il cognome: {cognome}\n") 
    except FileNotFoundError:
        print(f"Il file non esiste!\n") 

def mostrare_dipendenti_ordinati_per_reparto(file_csv):
    try:
        with open(file_csv, mode="r", newline="", encoding="utf-8") as f:
            dipendenti = list(csv.reader(f))
        print("Ecco i dipendenti dell'azienda! ordinati alfabeticamente per reparto\n")  
    
        dipendeti_ordinati = sorted(dipendenti, key=lambda x: x["reparto"].lower())
        for dipendente in dipendeti_ordinati:
           print(dipendete, "\n")  
    except FileNotFoundError:
        print("Non sono presenti dipendenti salvati nel csv!")

def aggiornamento_file_dipendeti(dipendenti):

    colonne = dipendenti[0].keys()

    with open(file_csv, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=colonne)
    
    if f.tell() == 0:
        writer.writeheader()
    
    for dipendente in dipendenti:
        writer.writerow(dipendente)


menu_acceso = True
print('Benventuto nel Gesionale Dipendeti!')
dipendenti = []
while menu_acceso:
    print("Menù\n 1) Mostrare dipendenti\n 2) Ricerca dipendenti per cognome\n 3) Inserire un nuovo dipendete\n 4) Caricare i dipendeti nel csv\n 5) Chiudi il gestionale")
    scelta_utente = input("Inserisci il numero corrispondete alla tua scelta\n >: ")
    
    if scelta_utente == '5':
        print("Arrivederci!")
        menu_acceso = False

    elif scelta_utente == '4':
        if len(dipendenti) != 0:
            print("Caricati i dipendeti nel csv\n")
            aggiornamento_file_dipendeti(dipendenti)
        else:
            print("Non ci sono dipedneti da caricare!\n")

    elif scelta_utente == '3':
        print("Inseriamo un nuovo dipendete!")
        dipendete = nuovo_dipendete()
        dipendenti.append(dipendete)

    elif scelta_utente == '2':
        print("Cerchiamo tra i dipendenti!")
        ricerca_dipendete_per_cognome(file_csv)

    elif scelta_utente == '1':
        mostrare_dipendenti_ordinati_per_reparto(file_csv)

    else: 
        print("La scelta eseguita non è corretta!")
