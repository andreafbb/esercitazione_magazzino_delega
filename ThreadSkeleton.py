from threading import Thread, current_thread
import socket

class ThreadSkeleton(Thread):
    #I singoli thread hanno il compito di decifrare la stringa
    #che viene inviata dal client nel formato operazione-articolo-id
    
    def __init__(self, conn, thd_name, skeleton):
        super().__init__(name=thd_name)
        self.conn = conn
        self.skeleton = skeleton
    
    def run(self):
        
        message = self.conn.recv(self.skeleton.bufsize).decode('utf-8')
        print(f"[{current_thread().name}] Messaggio ricevuto {message}")
        
        result = None
        parts = message.split("-")
        operazione = parts[0]
        
        if operazione == "deposita":
            result = self.skeleton.deposita(parts[1], int(parts[2]))
            
        elif operazione == "preleva":
            result = self.skeleton.preleva(parts[1])
            
        else:
            print(f"[{current_thread().name}] Nome operazione {operazione} non valida")
        
        if result is not None:
            self.conn.send(str(result).encode('utf-8'))
        else:
            self.conn.send("Errore: operazione non valida".encode('utf-8'))
        self.conn.close()
        