import socket
import threading
import sys
import json

class MessKliens:
    def __init__(self, host='localhost', port=5555):
        self.host = host
        self.port = port
        self.socket = None
        self.running = False

    def connect(self):

        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.running = True

            name = input("Add meg a felhasznalo neved").strip()

            if not name:
                name = "Ismeretlen"

            self.socket.send(json.dumps({
                "type": "set_name",
                "name": name
            }).encode("utf-8"))


            print(f"Sikeresn csatlakozott: {self.host} : {self.port}")
            print("Uzenet iras megkezdese:  kuldeshez Enter kilepeshez exit\n")

            fogado_thread =threading.Thread(target=self.receive_messages)
            fogado_thread.daemon = True
            fogado_thread.start()

            self.send_messages()

        except ConnectionRefusedError:
            print("Sikertelen csatlakozas a szerverhez, valami problema adodott")
        except Exception as e:
            print(f"Csatlakozasi hiba: {e}")
        finally:
            self.disconnect()

    def receive_messages(self):
        buffer = ""
        while self.running:
            try:
                msg = self.socket.recv(1024).decode("utf-8")
                if not msg:
                    print("\nKapcsolat megszakadt")
                    self.running = False
                    break

                buffer += msg
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                        if data.get("type") == "message":
                            print(f"{data.get('sender', 'Szerver')} : {data.get('text')}")
                        elif data.get("type") == "info":
                            print(f"[INFO] {data.get('text')}")
                    except json.JSONDecodeError:
                        print("Nem sikerult az uzenet JSON-kent ertelmezni:", line)

            except Exception as e:
                if self.running:
                    print(f"\nHiba az uzenet fogadasakor: {e}")
                self.running = False
                break


    def send_messages(self):
        while self.running:
            try:
                uzenet = input()

                if not self.running:
                    break

                msg_data = {
                    "type" : "message",
                    "text" : uzenet
                }

                self.socket.send(json.dumps(msg_data).encode("utf-8"))

                if uzenet.lower() == "exit" or uzenet.lower() == "kilep":
                    self.running = False
                    break

            except EOFError:
                #Ctrl+D vagy EOF eseten
                self.running = False
                break
            except KeyboardInterrupt:
                #Ctrl+C eseten
                print("\n")
                self.running = False
                break
            except Exception as e:
                print(f"Hiba a kuldes kozben")
                self.running = False
                break

    def disconnect(self):
        self.running = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print("Lecsatlakoztatva")

if __name__ == "__main__":
    host = 'localhost'
    port = 5555

    if len(sys.argv) > 1:
        host = sys.argv[1]
    if len(sys.argv) > 2:
        port = int(sys.argv[2])

    kliens = MessKliens(host,port)
    kliens.connect()