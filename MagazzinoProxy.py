from IMagazzino import IMagazzino
from socket import socket, AF_INET, SOCK_STREAM

class MagazzinoProxy(IMagazzino):
    
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.bufsize = 1024
    
    #Qui dovremmo inviare il messaggio con struttura deposita-articolo-id
    def deposita(self, articolo, id):
        sock = socket(AF_INET, SOCK_STREAM)
        sock.connect((self.ip, self.port))
        
        message = f"deposita-{articolo}-{id}"
        print(f"[PROXY] Invio del messaggio {message} al server")
        sock.send(message.encode('utf-8'))
        response = sock.recv(self.bufsize).decode('utf-8')
        sock.close()
        
        #Deposita restituisce un booleano, che qui controlleremo
        if response == "True":
            print(f"[PROXY] Ricevuto dal server {response}: servizio utilizzato correttamente")
        else:
            print(f"[PROXY] Ricevuto dal server {response}: operazione non riuscita")
        return response == "True" #Ritorna vero se è stato inviato True dal server
    
    def preleva(self, articolo):
        sock = socket(AF_INET, SOCK_STREAM)
        sock.connect((self.ip, self.port))
        
        message = f"preleva-{articolo}"
        print(f"[PROXY] Invio del messaggio {message} al server")
        sock.send(message.encode('utf-8'))
        response = sock.recv(self.bufsize).decode('utf-8')
        sock.close()
        
        #Qui invece riceveremo un intero
        if int(response) == -1:
            print(f"[PROXY] Ricevuto dal server {response}: operazione non riuscita")
        else:
            print(f"[PROXY] Ricevuto dal server {response}: servizio utilizzato correttamente")
        return int(response)