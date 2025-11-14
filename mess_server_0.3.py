
import socket
import threading
import json
import random

class Kliens:
    def __init__(self, client_socket, address, szerver):
        self.socket = client_socket
        self.address = address
        self.szerver = szerver
        self.felhasznalo_nev = f"Kliens_{address[1]}"
        self.score = 0 

    def listener(self):
        try:
            welcome_msg = {
                "type": "info",
                "text": f"Üdvözöljük a 11 es párbaj játékban! Te a {self.felhasznalo_nev} vagy"
            }
            self.socket.send((json.dumps(welcome_msg)+ "\n").encode("utf-8"))

            while True:
                msg = self.socket.recv(1024)
                if not msg:
                    break
                try:
                    data = json.loads(msg.decode("utf-8"))
                    msg_type = data.get("type")


                    if msg_type == "1":
                        self.nev_beallitas(data)
                        # uj_nev = data.get("name", "").strip()
                        # if uj_nev:
                        #     print(f"{self.felhasznalo_nev} mostantol {uj_nev} neven ismert")
                        #     self.felhasznalo_nev = uj_nev
                        #     msg = json.dumps({
                        #         "type": "info",
                        #         "text": f"felhasznalonev beallitva: {uj_nev}"
                        #     }) + "\n"
                        #     self.socket.send(msg.encode("utf-8"))
                    elif msg_type == "4":
                        self.jatekosok_felsorolasa(data)

                    elif msg_type == "7" :
                        self.szerver.jatek(self,data)
                    
                    elif msg_type == "14":
                        self.kilepe_exit()

                        return
                    





                except json.JSONDecodeError:
                    print(f"Hibas JSON {self.address} - tol: {msg}")
                    continue

                # if uzenet.lower() == "exit" or uzenet.lower() == "kilep":
                #     print(f"{self.felhasznalo_nev} kilepett.")
                #     self.socket.send(json.dumps({
                #         "type": "info",
                #         "text": "Viszlat!"
                #     }).encode("utf-8"))

                #     break
                # print(f"{self.felhasznalo_nev} : {uzenet}")

                # self.szerver.broadcast_json({
                #     "type": "message",
                #     "sender": self.felhasznalo_nev,
                #     "text": uzenet
                # }, self)


        except Exception as e:
            print(f"Hiba a kliens kommunikacioban ({self.address}) : {e}")

        finally:
            self.szerver.client_disconnected(self)
            self.socket.close()

    def nev_beallitas(self,data):
        user_name = data.get("user_name")
        player_number = data.get("player_number")

        if not user_name:
            return
        
        if user_name in [k.felhasznalo_nev for k in self.szerver.kliensek]:
            self.socket.send(json.dumps({
                "type": 3,
                "msg": "Uj nevet kell beirni ez a nev mar foglalt!"

            }).encode("utf-8"))
            return
        

        self.felhasznalo_nev = user_name
        self.socket.send(json.dumps({
            "type" : 2,
            "msg" : "Sikeresen bejelentkeztel!",
            
        }).encode("utf-8"))

        if player_number % 2 == 0:
            self.szerver.max_players = int(player_number)
        else:
            self.socket.send(json.dumps({
                "type": 17,
                "msg": "Paros számu játékos kell a játékhoz!"

            }).encode("utf-8"))
            return

        self.szerver.update_player_list()


    def jatekosok_felsorolasa(self,data):
        self.socket.send(json.dumps({
            "type": 4
            "msg" : "Csatlakozott jatekosok"
            "player_list" : [k.felhasznalo_nev for k in self.szerver.kliensek]
        }).encode("utf-8"))
        
        


class Szerver:
    def __init__(self, host='localhost', port=5555):
        self.host = host
        self.port = port
        self.kliensek = []
        self.lock = threading.Lock()
        self.server_socket = None
        self.max_players = None

    def start(self):
        
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(10)

            print(f"A szerver elindult: {self.host} : {self.port}")
            print("Varakozik kliensekre.....")
            print("Kilepeshez nyomj exit/kilepes")

            while True:
                client_socket, address = self.server_socket.accept()
                print(f"Uj kliens csatlakozott {address}")

                uj_kliens = Kliens(client_socket, address, self)

                with self.lock:
                    self.kliensek.append(uj_kliens)

                self.broadcast_json({
                    "type": "info",
                    "text": f">>> {uj_kliens.felhasznalo_nev} csatlakozott a chathez"
                }, uj_kliens)

                kliens_thread = threading.Thread(target=uj_kliens.listener)
                kliens_thread.daemon = True
                kliens_thread.start()

        except KeyboardInterrupt:
            print("\n\nSzerver leallitasa...")
        except Exception as e:
            print(f"Szerver hiba{e}")
        finally:
            self.stop()

    def broadcast_json(self, data, felado):
        with self.lock:
            msg = json.dumps(data).encode("utf-8")
            for kliens in self.kliensek:
                if kliens != felado:
                    try:
                        kliens.socket.send(msg)
                    except Exception as e:
                        print(f"Nem sikerült üzenetet küldeni {kliens.felhasznalo_nev}-nek: {e}")

    def client_disconnected(self,kliens):
        with self.lock:
            if kliens in self.kliensek:
                self.kliensek.remove(kliens)
                print(f"{kliens.felhasznalo_nev} eltavolitva a listabol. Aktiv kliensek: {len(self.kliensek)}")


                self.broadcast_json({
                    "type": "info",
                    "text": f">>> {kliens.felhasznalo_nev} kilepett a chatbol"
                    }, kliens)

    def stop(self):
        with self.lock:
            for kliens in self.kliensek:
                try:
                    kliens.socket.close()
                except:
                    pass
            self.kliensek.clear()

        if self.server_socket:
            self.server_socket.close()
        print("Szerver leallt")

if __name__ == "__main__":
    szerver = Szerver(host='localhost', port=5555)
    szerver.start()
            
