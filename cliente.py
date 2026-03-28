"""
Algoritmo de Berkeley - Cliente
Sistemas Distribuídos - FURB
Comunicação: TCP Sockets com protocolo JSON

Uso: python cliente.py [host] [offset_seg] [nome] [porta]
Ex:  python cliente.py localhost 5 Cliente-1 5000
"""

import socket
import json
import time
import sys
from datetime import datetime


# ═══════════════════════════════════════════════════════════
#  FUNÇÕES DE COMUNICAÇÃO TCP
# ═══════════════════════════════════════════════════════════

def enviar(sock, dados):
    """Envia um dicionário como JSON via TCP (delimitado por \\n)."""
    mensagem = (json.dumps(dados) + '\n').encode('utf-8')
    sock.sendall(mensagem)


def receber(sock):
    """Recebe um dicionário JSON via TCP (delimitado por \\n)."""
    buffer = b''
    while b'\n' not in buffer:
        pedaco = sock.recv(4096)
        if not pedaco:
            raise ConnectionError("Conexão encerrada pelo servidor")
        buffer += pedaco
    return json.loads(buffer.decode('utf-8').strip())


def formatar_tempo(timestamp):
    """Converte timestamp Unix para formato legível HH:MM:SS.ms"""
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime('%H:%M:%S') + f".{dt.microsecond // 1000:03d}"


# ═══════════════════════════════════════════════════════════
#  CLASSE DO CLIENTE BERKELEY
# ═══════════════════════════════════════════════════════════

class ClienteBerkeley:
    """
    Cliente do algoritmo de Berkeley.

    Responsabilidades:
    - Informar a diferença de tempo ao servidor
    - Aplicar o ajuste recebido
    """

    def __init__(self, host='localhost', porta=5000, offset=0.0, nome='Cliente-1'):
        """
        Args:
            host:   endereço do servidor
            porta:  porta TCP do servidor
            offset: deslocamento em segundos (simula relógio adiantado/atrasado)
            nome:   identificação do cliente
        """
        self.host = host
        self.porta = porta
        self.offset = offset
        self.nome = nome

    def relogio(self):
        """Retorna o tempo 'local' do cliente (tempo real + offset)."""
        return time.time() + self.offset

    def iniciar(self):
        """Conecta ao servidor e participa da sincronização."""

        # ── Criar socket TCP e conectar ──
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        print("=" * 55)
        print(f"  💻 {self.nome} — Berkeley Clock Sync")
        print("=" * 55)
        print(f"  Offset relógio: {self.offset:+.1f}s")
        print(f"  Hora atual:     {formatar_tempo(self.relogio())}")
        print(f"  Conectando a {self.host}:{self.porta}...")

        sock.connect((self.host, self.porta))
        print(f"  ✔ Conectado ao servidor!\n")

        # ── Enviar identificação ──
        enviar(sock, {"nome": self.nome})

        # ── Loop principal: espera comandos do servidor ──
        while True:
            mensagem = receber(sock)
            acao = mensagem["acao"]

            if acao == "solicitar_tempo":
                self._passo2_enviar_diferenca(sock, mensagem)

            elif acao == "ajustar":
                self._passo5_aplicar_ajuste(mensagem)

            elif acao == "verificar":
                self._verificar(sock)

            elif acao == "encerrar":
                print(f"\n  ✅ Sincronização concluída!")
                print(f"  Hora final: {formatar_tempo(self.relogio())}")
                break

        sock.close()

    # ───────────────────────────────────────────────────

    def _passo2_enviar_diferenca(self, sock, mensagem):
        """
        PASSO 2: Recebe o tempo do servidor, calcula a diferença
        entre o relógio local e o do servidor, e envia de volta.
        """
        tempo_servidor = mensagem["tempo_servidor"]
        meu_tempo = self.relogio()
        diferenca = meu_tempo - tempo_servidor

        print(f"  ┌─ PASSO 2: Servidor solicitou minha hora")
        print(f"  │  Minha hora:       {formatar_tempo(meu_tempo)}")
        print(f"  │  Hora do servidor: {formatar_tempo(tempo_servidor)}")
        print(f"  │  Diferença:        {diferenca:+.3f}s")
        print(f"  └─ → Enviando diferença ao servidor")

        enviar(sock, {"diferenca": diferenca})

    def _passo5_aplicar_ajuste(self, mensagem):
        """
        PASSO 5: Recebe o ajuste calculado pelo servidor
        e aplica no relógio local.
        """
        ajuste = mensagem["ajuste"]
        offset_antigo = self.offset
        hora_antes = self.relogio()

        # ── Aplica o ajuste ──
        self.offset += ajuste
        hora_depois = self.relogio()

        print(f"\n  ┌─ PASSO 5: Ajuste recebido do servidor")
        print(f"  │  Ajuste:       {ajuste:+.3f}s")
        print(f"  │  Offset:       {offset_antigo:+.3f}s → {self.offset:+.3f}s")
        print(f"  │  Hora ANTES:   {formatar_tempo(hora_antes)}")
        print(f"  │  Hora DEPOIS:  {formatar_tempo(hora_depois)}")
        print(f"  └─ ✔ Relógio ajustado!")

    def _verificar(self, sock):
        """Responde ao servidor com o tempo atual para verificação."""
        meu_tempo = self.relogio()
        enviar(sock, {"tempo": meu_tempo})
        print(f"\n  [VERIFICAÇÃO] Hora atual: {formatar_tempo(meu_tempo)}")


# ═══════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    host   = sys.argv[1]        if len(sys.argv) > 1 else 'localhost'
    offset = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    nome   = sys.argv[3]        if len(sys.argv) > 3 else 'Cliente-1'
    porta  = int(sys.argv[4])   if len(sys.argv) > 4 else 5000

    cliente = ClienteBerkeley(
        host=host,
        porta=porta,
        offset=offset,
        nome=nome
    )
    cliente.iniciar()
