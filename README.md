# Algoritmo de Berkeley — Sincronização de Relógios

Trabalho Prático 02 — Sistemas Distribuídos (FURB)

## Descrição
Implementação do algoritmo de Berkeley para sincronização de
relógios distribuídos, usando comunicação TCP via sockets em Python.

## Tecnologias
- **Linguagem:** Python 3.8+
- **Comunicação:** TCP Sockets
- **Protocolo:** JSON delimitado por newline

## Como executar

### 1. Iniciar o servidor (coordenador)
```bash
python servidor.py <offset> <num_clientes> <porta>
python servidor.py 0 2 5000
```

### 2. Iniciar os clientes (em terminais separados)
```bash
python cliente.py <host> <offset> <nome> <porta>
python cliente.py localhost 5 Cliente-1 5000
python cliente.py localhost -8 Cliente-2 5000
```

### 3. Pressionar ENTER no servidor para sincronizar

## Parâmetros
| Param | Servidor | Cliente | Default |
|-------|----------|---------|---------|
| offset | Deslocamento do relógio (s) | Deslocamento do relógio (s) | 0 / 5 |
| num_clientes | Qtd de clientes esperados | — | 2 |
| host | — | IP do servidor | localhost |
| nome | — | Nome do cliente | Cliente-1 |
| porta | Porta TCP | Porta TCP | 5000 |

## Algoritmo de Berkeley — Passos
1. Servidor envia seu tempo e solicita a hora dos clientes
2. Cada cliente calcula `diferença = tempo_local − tempo_servidor` e envia
3. Servidor calcula a média das diferenças (incluindo a própria = 0)
4. Servidor envia ajuste a cada cliente: `ajuste = média − diferença`
5. Cada cliente (e o servidor) aplica o ajuste em seu relógio
