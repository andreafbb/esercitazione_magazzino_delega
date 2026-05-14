from MagazzinoProxy import MagazzinoProxy
from random import choice, randint
from ThreadClient import ThreadClient
from sys import argv

IP = 'localhost'
PORT = int(argv[1])
NUM_THREADS = 5

if __name__ == "__main__":
    proxy = MagazzinoProxy(IP, PORT)

    print("[CLIENT] Client avviato")
    for i in range(NUM_THREADS):
        print("[CLIENT] Thread avviato")
        t = ThreadClient(f"THREAD-CLIENT-{i}", proxy, argv[2])
        t.start()
    
        