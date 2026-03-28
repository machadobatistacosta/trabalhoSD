"""
Algoritmo de Berkeley - Servidor Coordenador
Sistemas Distribuídos - FURB
Comunicação: TCP Sockets com protocolo JSON

Uso: python servidor.py [offset_seg] [num_clientes] [porta]
Ex:  python servidor.py 0 3 5000
"""

import socket
import json
import time
import sys
from datetime import datetime


# ═══════════════════════════════════════════════════════════
#  FUNÇÕES DE COMUNICAÇÃO TCP
# ═══════════════════════════════════════════════════════════

def enviar(conn, dados):
    """Envia um dicionário como JSON via TCP (delimitado por \\n)."""
    mensagem = (json.dumps(dados) + '\n').encode('utf-8')
    conn.sendall(mensagem)


def receber(conn):
    """Recebe um dicionário JSON via TCP (delimitado por \\n)."""
    buffer = b''
    while b'\n' not in buffer:
        pedaco = conn.recv(4096)
        if not pedaco:
            raise ConnectionError("Conexão encerrada pelo peer")
        buffer += pedaco
    return json.loads(buffer.decode('utf-8').strip())


def formatar_tempo(timestamp):
    """Converte timestamp Unix para formato legível HH:MM:SS.ms"""
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime('%H:%M:%S') + f".{dt.microsecond // 1000:03d}"


# ═══════════════════════════════════════════════════════════
#  CLASSE DO SERVIDOR BERKELEY
# ═══════════════════════════════════════════════════════════

class ServidorBerkeley:
    """
    Servidor coordenador do algoritmo de Berkeley.

    Responsabilidades:
    1. Solicitar a hora dos clientes
    2. Calcular a média dos tempos
    3. Enviar ajustes para cada cliente
    """

    def __init__(self, host='0.0.0.0', porta=5000, offset=0.0):
        """
        Args:
            host:   endereço de escuta
            porta:  porta TCP
            offset: deslocamento em segundos do relógio (simula drift)
        """
        self.host = host
        self.porta = porta
        self.offset = offset
        self.clientes = []  # lista de (conn, addr, nome)

    def relogio(self):
        """Retorna o tempo 'local' do servidor (tempo real + offset)."""
        return time.time() + self.offset

    def iniciar(self, num_clientes=2):
        """Inicia o servidor, aceita clientes e executa sincronização."""

        # ── Criar socket TCP ──
        servidor_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        servidor_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        servidor_socket.bind((self.host, self.porta))
        servidor_socket.listen(num_clientes)

        print("=" * 62)
        print("  🖥️  SERVIDOR BERKELEY — Sincronização de Relógios")
        print("=" * 62)
        print(f"  Endereço:       {self.host}:{self.porta}")
        print(f"  Offset relógio: {self.offset:+.1f}s")
        print(f"  Hora atual:     {formatar_tempo(self.relogio())}")
        print(f"  Aguardando {num_clientes} cliente(s)...\n")

        # ── Aceitar conexões dos clientes ──
        while len(self.clientes) < num_clientes:
            conn, addr = servidor_socket.accept()
            info = receber(conn)  # recebe identificação
            nome = info.get('nome', f'Cliente-{len(self.clientes) + 1}')
            self.clientes.append((conn, addr, nome))
            print(f"  ✔ {nome} conectado ({addr[0]}:{addr[1]})")

        print(f"\n  ✅ Todos os {num_clientes} clientes conectados!")
        input("\n  Pressione ENTER para sincronizar...\n")

        # ── Executar algoritmo ──
        self.sincronizar()

        # ── Encerrar ──
        for conn, addr, nome in self.clientes:
            enviar(conn, {"acao": "encerrar"})
            conn.close()
        servidor_socket.close()

    def sincronizar(self):
        """Executa os 5 passos do algoritmo de Berkeley."""

        print("=" * 62)
        print("  ⏱️  ALGORITMO DE BERKELEY — Início")
        print("=" * 62)

        # ─────────────────────────────────────────────────
        # PASSO 1: Servidor solicita a hora dos clientes
        # ─────────────────────────────────────────────────
        print("\n" + "─" * 62)
        print("  📌 PASSO 1: Servidor solicita a hora dos clientes")
        print("─" * 62)

        tempo_servidor = self.relogio()
        print(f"  Hora do servidor: {formatar_tempo(tempo_servidor)}")

        for conn, addr, nome in self.clientes:
            enviar(conn, {
                "acao": "solicitar_tempo",
                "tempo_servidor": tempo_servidor
            })

        print(f"  → Tempo enviado para {len(self.clientes)} cliente(s)")

        # ─────────────────────────────────────────────────
        # PASSO 2: Receber diferenças dos clientes
        # ─────────────────────────────────────────────────
        print("\n" + "─" * 62)
        print("  📌 PASSO 2: Clientes respondem com diferença de tempo")
        print("─" * 62)

        diferencas = {}
        diferencas["Servidor"] = 0.0  # o servidor tem diferença 0 consigo

        for conn, addr, nome in self.clientes:
            resposta = receber(conn)
            diff = resposta["diferenca"]
            diferencas[nome] = diff
            print(f"  {nome}: diferença = {diff:+.3f}s "
                  f"(hora ≈ {formatar_tempo(tempo_servidor + diff)})")

        print(f"\n  Servidor: diferença =  0.000s "
              f"(hora = {formatar_tempo(tempo_servidor)})")

        # ─────────────────────────────────────────────────
        # PASSO 3: Calcular a média (incluindo o servidor)
        # ─────────────────────────────────────────────────
        print("\n" + "─" * 62)
        print("  📌 PASSO 3: Servidor calcula a média dos tempos")
        print("─" * 62)

        todos_valores = list(diferencas.values())
        soma = sum(todos_valores)
        quantidade = len(todos_valores)
        media = soma / quantidade

        print(f"  Diferenças: ", end="")
        print(", ".join(f"{k}={v:+.3f}" for k, v in diferencas.items()))
        print(f"  Soma     = {soma:+.3f}s")
        print(f"  Qtd      = {quantidade}")
        print(f"  Média    = {soma:+.3f} / {quantidade} = {media:+.3f}s")

        # ─────────────────────────────────────────────────
        # PASSO 4: Enviar ajustes (média − diferença)
        # ─────────────────────────────────────────────────
        print("\n" + "─" * 62)
        print("  📌 PASSO 4: Servidor envia ajustes")
        print("  Fórmula: ajuste = média − diferença_do_cliente")
        print("─" * 62)

        # Ajuste do próprio servidor
        ajuste_servidor = media - 0.0
        offset_antigo = self.offset
        self.offset += ajuste_servidor

        print(f"\n  Servidor:")
        print(f"    ajuste = {media:+.3f} − (0.000) = {ajuste_servidor:+.3f}s")
        print(f"    offset: {offset_antigo:+.3f}s → {self.offset:+.3f}s")
        print(f"    nova hora: {formatar_tempo(self.relogio())}")

        # Ajuste de cada cliente
        for conn, addr, nome in self.clientes:
            diff_cliente = diferencas[nome]
            ajuste = media - diff_cliente

            enviar(conn, {
                "acao": "ajustar",
                "ajuste": ajuste
            })

            print(f"\n  {nome}:")
            print(f"    ajuste = {media:+.3f} − ({diff_cliente:+.3f}) = {ajuste:+.3f}s")

        # ─────────────────────────────────────────────────
        # PASSO 5: Verificação pós-sincronização
        # ─────────────────────────────────────────────────
        time.sleep(0.3)  # aguarda clientes aplicarem ajuste

        print("\n" + "─" * 62)
        print("  📌 PASSO 5: Verificação — relógios após sincronização")
        print("─" * 62)

        tempo_servidor_final = self.relogio()
        print(f"\n  Servidor:  {formatar_tempo(tempo_servidor_final)}")

        for conn, addr, nome in self.clientes:
            enviar(conn, {"acao": "verificar"})
            resp = receber(conn)
            t_cliente = resp["tempo"]
            diff_residual = t_cliente - tempo_servidor_final
            print(f"  {nome}: {formatar_tempo(t_cliente)}  "
                  f"(Δ residual: {diff_residual:+.4f}s)")

        print(f"\n{'=' * 62}")
        print(f"  ✅ SINCRONIZAÇÃO CONCLUÍDA COM SUCESSO!")
        print(f"{'=' * 62}\n")


# ═══════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    offset       = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    num_clientes = int(sys.argv[2])   if len(sys.argv) > 2 else 2
    porta        = int(sys.argv[3])   if len(sys.argv) > 3 else 5000

    servidor = ServidorBerkeley(porta=porta, offset=offset)
    servidor.iniciar(num_clientes=num_clientes)
