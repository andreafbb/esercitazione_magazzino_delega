from IMagazzino import IMagazzino
from threading import Lock, Condition

class RealMagazzino(IMagazzino):
    
    def __init__(self, size_coda=5):
        self.size_coda = size_coda
        #Nel costruttore inizializziamo le liste vuote che conterranno
        #le code, e le variabili condition con cui implementiamo
        #la logica di concorrenza tra thread
        
        self.coda_laptop = []
        self.coda_smartphone = []
        
        self.lock_smartphone = Lock()
        self.lock_laptop = Lock()
        
        self.cv_prod_smartphone = Condition(lock=self.lock_smartphone)
        self.cv_prod_laptop = Condition(lock=self.lock_laptop)
        
        self.cv_cons_smartphone = Condition(lock=self.lock_smartphone)
        self.cv_cons_laptop = Condition(lock=self.lock_laptop)
        
        file = open("laptop.txt", 'a')
        file.truncate(0)
        file.close()
        
        file = open("smartphone.txt", 'a')
        file.truncate(0)
        file.close()
    
    #Implemento delle funzioni per rendere più modulare il controllo
    #degli spazi disponibili e degli item disponibili
    def spazio_disp(self, coda) -> bool:
        return not (len(coda) == self.size_coda)
    
    def articolo_disp(self, coda) -> bool:
        return not (len(coda) == 0)
    
    #Ora facciamo l'override dei metodi deposita e preleva dell'interfaccia
    def deposita(self, articolo, id):
        success = True
        
        if articolo == "smartphone":
            self.deposito_articolo(self.coda_smartphone, self.cv_prod_smartphone, self.cv_cons_smartphone, articolo, id)
        
        elif articolo == "laptop":
            self.deposito_articolo(self.coda_laptop, self.cv_prod_laptop, self.cv_cons_laptop, articolo, id)
        
        else:
            print(f"[MAGAZZINO] Deposito non possibile articolo non valido: {articolo}")
            success = False
        return success
        
    
    def preleva(self, articolo):
        id = -1
        if articolo == "smartphone":
            id = self.prelievo_articolo(self.coda_smartphone, self.cv_prod_smartphone, self.cv_cons_smartphone, articolo)
        
        elif articolo == "laptop":
            id = self.prelievo_articolo(self.coda_laptop, self.cv_prod_laptop, self.cv_cons_laptop, articolo)
        
        else:
            print(f"[MAGAZZINO] Prelievo non possibile articolo non valido: {articolo}")
        return id
    
    #Queste funzioni servono a generalizzare la logica per smartphone e laptop
    def deposito_articolo(self, coda: list, cv_prod: Condition, cv_cons: Condition, articolo, id: int):
        with cv_prod:
            #Aspetto che ci sia spazio disponibile per prelevare
            while not self.spazio_disp(coda):
                cv_prod.wait()
            #Sezione critica
            coda.append(id)
            print(f"[MAGAZZINO] Deposito {articolo} con id: {id}")
            #Sveglio i consumatori
            cv_cons.notify_all()
    
    def prelievo_articolo(self, coda: list, cv_prod: Condition, cv_cons: Condition, articolo) -> int:
        with cv_cons:
            #Controllo che ci siano articoli disponibili da prelevare
            while not self.articolo_disp(coda):
                cv_cons.wait()
            #Prendo il valore da fare pop
            id = coda.pop(0)
            print(f"[MAGAZZINO] Prelevo {articolo} con id: {id}")
            with open(f"{articolo}.txt", 'a') as file:
                file.write(f"{id}\n")
            
            #Sveglio i produttori
            cv_prod.notify_all()
        return id