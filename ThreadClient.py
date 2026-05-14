from threading import Thread, current_thread
from time import sleep
from random import randint, choice

articoli = ["smartphone", "laptop"]

class ThreadClient(Thread):
    
    def __init__(self, thd_name, proxy, servizio, num_reqs = 3):
        super().__init__(name = thd_name)
        self.proxy = proxy
        self.servizio = servizio
        self.num_reqs = num_reqs
    
    def run(self):
        
        if self.servizio == "deposita":
            for i in range(self.num_reqs):
                
                id = randint(1, 100)
                articolo = choice(articoli)
                
                sleep(randint(2,4))
                print(f"[{current_thread().name}] Effettuo un deposito")
                self.proxy.deposita(articolo, id)
            
        elif self.servizio == "preleva":
            for i in range(self.num_reqs):
                
                articolo = choice(articoli)
                
                sleep(randint(2,4))
                print(f"[{current_thread().name}] Effettuo un prelievo")
                self.proxy.preleva(articolo)
            