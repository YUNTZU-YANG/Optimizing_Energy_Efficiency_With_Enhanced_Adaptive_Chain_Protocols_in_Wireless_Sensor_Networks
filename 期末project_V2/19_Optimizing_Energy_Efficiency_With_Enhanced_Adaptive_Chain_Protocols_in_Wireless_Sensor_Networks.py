import numpy as np
import math
import csv
import matplotlib.pyplot as plt

# 能量模型參數
Eelec = 50e-9       # nJ/bit
Efs = 10e-12        # pJ/bit/m²
Emp = 0.0013e-12    # pJ/bit/m⁴
EDA = 5e-9          # nJ/bit
do = math.sqrt(Efs / Emp)
PACKET_SIZE = 2000  # bits
NUM_PACKET = 10

class Node:
    def __init__(self, id, x, y, energy):
        self.id = id
        self.x = x
        self.y = y
        self.energy = energy
        self.is_alive = True
        self.G = 0
        self.sector = None

    def distance(self, x, y):
        return math.sqrt((self.x - x)**2 + (self.y - y)**2)

def transmit_energy(packet_size, distance):
    if distance > do:
        return Eelec * packet_size + Emp * packet_size * distance**4
    return Eelec * packet_size + Efs * packet_size * distance**2

def receive_energy(packet_size):
    return (Eelec + EDA) * packet_size

def simulate_protocol(protocol='O3E', num_nodes=100, field_size=(100, 100), sink=(50, 200),
                      init_energy=0.25, P=0.0, max_rounds=1000, verbose=False):
    # 初始化節點
    nodes = [Node(i, np.random.uniform(0, field_size[0]), np.random.uniform(0, field_size[1]), 
                  init_energy) for i in range(num_nodes)]
    for node in nodes:
        node.sector = 'left' if node.x < sink[0] else 'right'
    
    alive_history = []
    energy_history = []
    first_dead = None
    ch_counts = []

    for round_num in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))
        total_energy = sum(n.energy for n in alive_nodes)
        energy_history.append(total_energy)
        
        if len(alive_nodes) < num_nodes and first_dead is None:
            first_dead = round_num

        # 叢集頭選擇
        cluster_heads = []
        for node in alive_nodes:
            if node.G <= 0:
                if protocol == 'LEACH':
                    threshold = P / (1 - P * (round_num % round(1/P)))
                elif protocol == 'O3E':
                    a = node.energy / init_energy
                    sector_factor = 1.0 if node.sector == 'left' else 0.8
                    threshold = (P / (1 - P * (round_num % round(1/P)))) * a * sector_factor
                if np.random.rand() < threshold:
                    cluster_heads.append(node)
                    node.G = round(1/P) - 1
            else:
                node.G -= 1
        ch_counts.append(len(cluster_heads))

        # 叢集形成
        clusters = {ch.id: [] for ch in cluster_heads}
        for node in alive_nodes:
            if node not in cluster_heads:
                if protocol == 'O3E':
                    same_sector_chs = [ch for ch in cluster_heads if ch.sector == node.sector]
                    closest_ch = min(same_sector_chs, key=lambda ch: node.distance(ch.x, ch.y), default=None)
                else:  # LEACH
                    closest_ch = min(cluster_heads, key=lambda ch: node.distance(ch.x, ch.y), default=None)
                    if closest_ch:
                        clusters[closest_ch.id].append(node)
                        for _ in range(NUM_PACKET):
                            d = node.distance(closest_ch.x, closest_ch.y)
                            node.energy -= transmit_energy(PACKET_SIZE, d)
                            if node.energy <= 0:
                                node.is_alive = False
                                break

        if protocol == 'LEACH':
            # LEACH 數據傳輸
            for ch in cluster_heads:
                if not ch.is_alive:
                    continue
                members = clusters.get(ch.id, [])
                for _ in range(NUM_PACKET):
                    e_rx = len(members) * receive_energy(PACKET_SIZE)
                    ch.energy -= e_rx
                    d = ch.distance(*sink)
                    ch.energy -= transmit_energy(PACKET_SIZE, d)
                    if ch.energy <= 0:
                        ch.is_alive = False
                        break

        elif protocol == 'O3E':
            # O3EACP 鏈形成與傳輸
            left_sector = [ch for ch in cluster_heads if ch.sector == 'left' and ch.is_alive]
            right_sector = [ch for ch in cluster_heads if ch.sector == 'right' and ch.is_alive]

            def chain_and_transmit(sector):
                if not sector:
                    return
                # 距離-based 貪婪鏈形成
                chain = []
                remaining = sector[:]
                current = min(remaining, key=lambda ch: ch.distance(*sink))
                chain.append(current)
                remaining.remove(current)
                while remaining:
                    next_ch = min(remaining, key=lambda ch: ch.distance(current.x, current.y))
                    chain.append(next_ch)
                    remaining.remove(next_ch)
                    current = next_ch

                # 沿鏈傳輸
                for i, ch in enumerate(chain):
                    if not ch.is_alive:
                        continue
                    members = clusters.get(ch.id, [])
                    for _ in range(NUM_PACKET):
                        e_rx = len(members) * receive_energy(PACKET_SIZE)
                        ch.energy -= e_rx
                        if i < len(chain) - 1 and chain[i+1].is_alive:
                            d = ch.distance(chain[i+1].x, chain[i+1].y)
                        else:
                            d = ch.distance(*sink)
                        ch.energy -= transmit_energy(PACKET_SIZE, d)
                        if ch.energy <= 0:
                            ch.is_alive = False
                            break

            chain_and_transmit(left_sector)
            chain_and_transmit(right_sector)

        if verbose and round_num % 100 == 0:
            print(f"[{protocol}] Round {round_num}: {len(alive_nodes)} nodes alive, CHs={len(cluster_heads)}")

    # 保存結果到 CSV
    with open(f'results_{protocol.lower()}.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Round', 'Alive_Nodes', 'Total_Energy', 'Cluster_Heads'])
        for r in range(len(alive_history)):
            writer.writerow([r+1, alive_history[r], energy_history[r], ch_counts[r]])

    return {
        'energy_history': energy_history,
        'alive_history': alive_history,
        'first_dead': first_dead,
        'total_rounds': len(alive_history)
    }

def main(round):
    # 模擬參數
    params = {
        'num_nodes': 100,
        'field_size': (200, 400),
        'sink': (50, 200),
        'init_energy': 0.25,
        'P': 0.05,
        'max_rounds': round,
        'verbose': True
    }
    #領域越大，能量差越大
    #執行回數越多，能量差就多

    # 執行 LEACH 模擬
    print("Starting LEACH Simulation")
    leach_results = simulate_protocol(protocol='LEACH', **params)
    print(f"[LEACH] Simulation Completed")
    print(f"Total Rounds: {leach_results['total_rounds']}")
    print(f"First Node Death: {leach_results['first_dead']}")
    print(f"Final Alive Nodes: {leach_results['alive_history'][-1]}")
    print(f"Final Energy Left: {leach_results['energy_history'][-1]:.6f} J\n")

    # 執行 O3EACP 模擬
    print("Starting O3EACP Simulation")
    o3eacp_results = simulate_protocol(protocol='O3E', **params)
    print(f"[O3EACP] Simulation Completed")
    print(f"Total Rounds: {o3eacp_results['total_rounds']}")
    print(f"First Node Death: {o3eacp_results['first_dead']}")
    print(f"Final Alive Nodes: {o3eacp_results['alive_history'][-1]}")
    print(f"Final Energy Left: {o3eacp_results['energy_history'][-1]:.6f} J")

    # 繪製比較圖表
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))
    
    # 存活節點數圖表
    ax1.plot(leach_results['alive_history'], label='LEACH', color='blue')
    ax1.plot(o3eacp_results['alive_history'], label='O3EACP', color='red')
    ax1.set_xlabel('Round')
    ax1.set_ylabel('Alive Nodes')
    ax1.set_title('Alive Nodes vs. Round')
    ax1.legend()
    ax1.grid(True)

    # 總剩餘能量圖表
    ax2.plot(leach_results['energy_history'], label='LEACH', color='blue')
    ax2.plot(o3eacp_results['energy_history'], label='O3EACP', color='red')
    ax2.set_xlabel('Round')
    ax2.set_ylabel('Total Energy (J)')
    ax2.set_title('Total Energy vs. Round')
    ax2.legend()
    ax2.grid(True)

    plt.tight_layout()
    plt.savefig( f'{params["max_rounds"]} round'+'comparison.png', dpi=300)
    plt.close()
    print("\nComparison chart saved as 'comparison.png'")
    print(f"Left Energy Reduction: {(( o3eacp_results['energy_history'][-1]-leach_results['energy_history'][-1]) / o3eacp_results['energy_history'][-1]) * 100 }%")

if __name__ == '__main__':
    i = 50
    while i <= 1600:
        main(i)
        i = i* 2