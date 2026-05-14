#Interfaccia che offre i servizi da implementare deposita e preleva
from abc import ABC, abstractmethod

class IMagazzino(ABC):
    
    #Questo metodo ritornerà un valore booleano quando un deposito
    #andrà a buon fine oppure no
    @abstractmethod
    def deposita(self, articolo, id) -> bool:
        raise NotImplementedError
    
    #Questo invece ritorna un valore intero che rappresenta l'id
    #dell'articolo prelevato, -1 se non va a buon fine
    @abstractmethod
    def preleva(self, articolo) -> int:
        raise NotImplementedError
    