#Qui andremo a creare le istanze delle classi Skeleton e RealMagazzino
from RealMagazzino import RealMagazzino
from MagazzinoSkeleton import MagazzinoSkeleton

IP = 'localhost'
PORT = 0

def serve():
    magazzino = RealMagazzino(5)
    skeleton = MagazzinoSkeleton(IP, PORT, magazzino)
    skeleton.runSkeleton()

if __name__ == "__main__":
    serve()