from IMagazzino import IMagazzino
from RealMagazzino import RealMagazzino
from socket import socket, AF_INET, SOCK_STREAM, close
from ThreadSkeleton import ThreadSkeleton

#Qui implementiamo invece la 
class MagazzinoSkeleton(IMagazzino):
    
    def __init__(self, ip, port, delegate: RealMagazzino):
        self.ip = ip
        self.port = port
        self.delegate = delegate
        self.bufsize = 1024
    
    #Ora implementiamo la delega vera e propria che effettuerà
    #lo skeleton una volta chiamato dal thread
    def deposita(self, articolo, id):
        return self.delegate.deposita(articolo, id)
    def preleva(self, articolo):
        return self.delegate.preleva(articolo)
    
    def runSkeleton(self):
        #Ora ragioniamo sulla parte di connessione e socket lato server
        sock = socket(AF_INET, SOCK_STREAM)
        sock.bind((self.ip, self.port))
        sock.listen(5)
        print(f"[SKELETON] Server attivo sul port: {sock.getsockname()[1]}")
        
        #Qui andiamo a startare un ThreadSkeleton ad ogni richiesta
        i = 0
        try:
            while True:
                conn, addr = sock.accept()
                i+=1
                #Faccio partire il Thread Skeleton con i suoi parametri
                t = ThreadSkeleton(conn, f"SKELETON THREAD-{i}", self)
                t.start()
        except KeyboardInterrupt:
            print("[SKELETON] Server terminato")
        finally:
            sock.close()
