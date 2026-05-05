import numpy as np
import matplotlib.pyplot as plt

# ========================== 全域參數 ==========================
E_ELEC = 50e-9
EPSILON_AMP = 100e-12
PACKET_SIZE = 2000  # bits

# ========================== 節點類別 ==========================
class Node:
    def __init__(self, node_id, x, y, init_energy):
        self.id = node_id
        self.x = x
        self.y = y
        self.energy = init_energy
        self.is_alive = True
        self.is_CH = False

    def distance(self, x, y):
        return np.sqrt((self.x - x)**2 + (self.y - y)**2)

# ========================== 能量模型 ==========================
def transmit_energy(k, d):
    return E_ELEC * k + EPSILON_AMP * k * d**2

def receive_energy(k):
    return E_ELEC * k

# ========================== LEACH 模擬函數 ==========================
def simulate_leach(num_nodes=100, field_size=(100, 100), sink=(50, 200),
                   init_energy=0.25, P=0.05, max_rounds=1000, verbose=False):
    # 初始化節點
    nodes = [Node(i, 
                  np.random.uniform(0, field_size[0]), 
                  np.random.uniform(0, field_size[1]), 
                  init_energy) for i in range(num_nodes)]

    alive_history = []
    energy_history = []
    for round in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))

        total_energy = sum(n.energy for n in nodes if n.is_alive)
        energy_history.append(total_energy)

        # 選 cluster head
        cluster_heads = []
        for node in alive_nodes:
            if np.random.rand() < P:
                node.is_CH = True
                cluster_heads.append(node)

        clusters = {ch.id: [] for ch in cluster_heads}

        # 節點加入最近 cluster head 並傳送資料
        for node in alive_nodes:
            if not node.is_CH:
                min_d = float('inf')
                chosen_ch = None
                for ch in cluster_heads:
                    d = node.distance(ch.x, ch.y)
                    if d < min_d:
                        min_d = d
                        chosen_ch = ch
                if chosen_ch:
                    clusters[chosen_ch.id].append(node)
                    e = transmit_energy(PACKET_SIZE, node.distance(chosen_ch.x, chosen_ch.y))
                    node.energy -= e
                    if node.energy <= 0:
                        node.is_alive = False

        # CH 接收並傳送資料到 sink
        for ch in cluster_heads:
            members = clusters[ch.id]
            e_rx = len(members) * receive_energy(PACKET_SIZE)
            e_tx = transmit_energy(PACKET_SIZE, ch.distance(*sink))
            ch.energy -= (e_rx + e_tx)
            if ch.energy <= 0:
                ch.is_alive = False

        # 清除 CH 標記
        for node in nodes:
            node.is_CH = False

        if verbose and round % 100 == 0:
            print(f"Round {round}: {len(alive_nodes)} nodes alive")

    return energy_history, alive_history


def simulate_pegasis(num_nodes=100, field_size=(100, 100), sink=(50, 200),
                     init_energy=0.25, max_rounds=1000, verbose=False):
    # 初始化節點
    nodes = [Node(i,
                  np.random.uniform(0, field_size[0]),
                  np.random.uniform(0, field_size[1]),
                  init_energy) for i in range(num_nodes)]

    alive_history = []
    chain_order = []  # 保留鏈接順序
    energy_history = []
    for round in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))


        total_energy = sum(n.energy for n in nodes if n.is_alive)
        energy_history.append(total_energy)


        # 重建 chain：當第一次 or 死太多的時候
        if not chain_order or len([n for n in chain_order if n.is_alive]) < len(chain_order) * 0.8:
            # 只用還活著的節點建立鏈
            chain_order = sorted(alive_nodes, key=lambda n: (n.x, n.y))

        if not chain_order:
            break  # 所有節點死亡

        # 選出 leader node
        leader_idx = round % len(chain_order)
        leader = chain_order[leader_idx]
        if not leader.is_alive:
            # 找下個活著的 leader
            leader = next((n for n in chain_order if n.is_alive), None)
            if not leader:
                break

        # 進行資料聚合：從兩端向 leader 聚合
        for i in range(len(chain_order)):
            sender = chain_order[i]
            if not sender.is_alive or sender.id == leader.id:
                continue

            # 找 receiver：左傳 or 右傳
            if i < leader_idx:
                # 向右傳
                j = i + 1
                while j < len(chain_order) and not chain_order[j].is_alive:
                    j += 1
            else:
                # 向左傳
                j = i - 1
                while j >= 0 and not chain_order[j].is_alive:
                    j -= 1

            if j < 0 or j >= len(chain_order):
                continue  # 沒找到 receiver
            receiver = chain_order[j]
            if not receiver.is_alive:
                continue

            # 傳送資料
            d = sender.distance(receiver.x, receiver.y)
            e_tx = transmit_energy(PACKET_SIZE, d)
            e_rx = receive_energy(PACKET_SIZE)

            sender.energy -= e_tx
            receiver.energy -= e_rx
            if sender.energy <= 0:
                sender.is_alive = False
            if receiver.energy <= 0:
                receiver.is_alive = False

        # leader 傳送資料到 sink
        if leader.is_alive:
            d_sink = leader.distance(*sink)
            e_tx_sink = transmit_energy(PACKET_SIZE, d_sink)
            leader.energy -= e_tx_sink
            if leader.energy <= 0:
                leader.is_alive = False

        if verbose and round % 100 == 0:
            print(f"[PEGASIS] Round {round}: {len(alive_nodes)} nodes alive")

    return energy_history, alive_history



def simulate_eeacp(num_nodes=100, field_size=(100, 100), sink=(50, 200),
                   init_energy=0.25, P=0.05, max_rounds=1000, verbose=False):
    nodes = [Node(i, 
                  np.random.uniform(0, field_size[0]), 
                  np.random.uniform(0, field_size[1]), 
                  init_energy) for i in range(num_nodes)]
    alive_history = []
    energy_history = []
    for round in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))

        total_energy = sum(n.energy for n in nodes if n.is_alive)
        energy_history.append(total_energy)


        # cluster head 選擇（與 LEACH 相同）
        cluster_heads = []
        for node in alive_nodes:
            if np.random.rand() < P:
                cluster_heads.append(node)

        clusters = {ch.id: [] for ch in cluster_heads}
        for node in alive_nodes:
            if node not in cluster_heads:
                closest_ch = min(cluster_heads, key=lambda ch: node.distance(ch.x, ch.y), default=None)
                if closest_ch:
                    clusters[closest_ch.id].append(node)
                    d = node.distance(closest_ch.x, closest_ch.y)
                    e_tx = transmit_energy(PACKET_SIZE, d)
                    node.energy -= e_tx
                    if node.energy <= 0:
                        node.is_alive = False

        # 對 cluster heads 之間做鏈狀鏈接，按距離 sink 遞近
        sorted_chs = sorted(cluster_heads, key=lambda ch: ch.distance(*sink), reverse=True)
        for i in range(len(sorted_chs)):
            ch = sorted_chs[i]
            members = clusters.get(ch.id, [])
            e_rx = len(members) * receive_energy(PACKET_SIZE)
            ch.energy -= e_rx
            if ch.energy <= 0:
                ch.is_alive = False
                continue

            if i < len(sorted_chs) - 1:
                next_ch = sorted_chs[i + 1]
                d = ch.distance(next_ch.x, next_ch.y)
                e_tx = transmit_energy(PACKET_SIZE, d)
            else:
                d = ch.distance(*sink)
                e_tx = transmit_energy(PACKET_SIZE, d)
            ch.energy -= e_tx
            if ch.energy <= 0:
                ch.is_alive = False

        if verbose and round % 100 == 0:
            print(f"[EEACP] Round {round}: {len(alive_nodes)} nodes alive")

    return energy_history, alive_history
# 在此之前你需要有 Node 類別與能量模型（E_ELEC、EPSILON_AMP、transmit_energy、receive_energy）
# 假設這些已經定義在同一檔案中

def simulate_o3eacp(num_nodes=100, field_size=(100, 100), sink=(50, 200),
                    init_energy=0.25, P=0.05, max_rounds=1000, verbose=False):
    nodes = [Node(i, 
                  np.random.uniform(0, field_size[0]), 
                  np.random.uniform(0, field_size[1]), 
                  init_energy) for i in range(num_nodes)]
    alive_history = []
    energy_history = []
    for round in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))
        total_energy = sum(n.energy for n in nodes if n.is_alive)
        energy_history.append(total_energy)
        
        # 選 cluster head
        cluster_heads = []
        for node in alive_nodes:
            if np.random.rand() < P:
                cluster_heads.append(node)

        # 分配 cluster members
        clusters = {ch.id: [] for ch in cluster_heads}
        for node in alive_nodes:
            if node not in cluster_heads:
                closest_ch = min(cluster_heads, key=lambda ch: node.distance(ch.x, ch.y), default=None)
                if closest_ch:
                    clusters[closest_ch.id].append(node)
                    d = node.distance(closest_ch.x, closest_ch.y)
                    e_tx = transmit_energy(PACKET_SIZE, d)
                    node.energy -= e_tx
                    if node.energy <= 0:
                        node.is_alive = False

        # === O3EACP chaining phase: 以 sink 為中心分左右區域 ===
        left_sector = [ch for ch in cluster_heads if ch.x <= sink[0]]
        right_sector = [ch for ch in cluster_heads if ch.x > sink[0]]

        def chain_and_transmit(sector):
            if not sector:
                return
            # 按照 y 座標從遠到近排序
            chain = sorted(sector, key=lambda ch: ch.y, reverse=True)
            for i in range(len(chain)):
                ch = chain[i]
                members = clusters.get(ch.id, [])
                e_rx = len(members) * receive_energy(PACKET_SIZE)
                ch.energy -= e_rx
                if ch.energy <= 0:
                    ch.is_alive = False
                    continue

                if i < len(chain) - 1:
                    next_ch = chain[i + 1]  # 下一個距離 sink 更近的 CH
                    d = ch.distance(next_ch.x, next_ch.y)
                else:
                    d = ch.distance(*sink)  # 最後一個傳到 sink
                e_tx = transmit_energy(PACKET_SIZE, d)
                ch.energy -= e_tx
                if ch.energy <= 0:
                    ch.is_alive = False

        chain_and_transmit(left_sector)
        chain_and_transmit(right_sector)

        if verbose and round % 100 == 0:
            print(f"[O3EACP] Round {round}: {len(alive_nodes)} nodes alive")

    return energy_history, alive_history

def simulate_o3eacp_advanced(num_nodes=100, field_size=(100, 100), sink=(50, 200),
                              init_energy=0.25, P=0.05, max_rounds=1000, verbose=False):
    nodes = [Node(i, 
                  np.random.uniform(0, field_size[0]), 
                  np.random.uniform(0, field_size[1]), 
                  init_energy) for i in range(num_nodes)]
    
    max_distance = np.sqrt(field_size[0]**2 + field_size[1]**2)  # 用來標準化距離
    alive_history = []
    energy_history = []

    for round in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))
        total_energy = sum(n.energy for n in alive_nodes)
        energy_history.append(total_energy)

        # ==== 進階 CH 選擇邏輯 ====
        cluster_heads = []
        for node in alive_nodes:
            distance_factor = node.distance(*sink) / max_distance
            energy_factor = node.energy / init_energy
            score = energy_factor * distance_factor
            if np.random.rand() < score * P:
                cluster_heads.append(node)

        # 分配成員節點
        clusters = {ch.id: [] for ch in cluster_heads}
        for node in alive_nodes:
            if node not in cluster_heads:
                closest_ch = min(cluster_heads, key=lambda ch: node.distance(ch.x, ch.y), default=None)
                if closest_ch:
                    clusters[closest_ch.id].append(node)
                    d = node.distance(closest_ch.x, closest_ch.y)
                    e_tx = transmit_energy(PACKET_SIZE, d)
                    node.energy -= e_tx
                    if node.energy <= 0:
                        node.is_alive = False

        # === O3EACP chaining phase: 以 sink 為中心分左右區域 ===
        left_sector = [ch for ch in cluster_heads if ch.x <= sink[0]]
        right_sector = [ch for ch in cluster_heads if ch.x > sink[0]]

        def chain_and_transmit(sector):
            if not sector:
                return
            chain = sorted(sector, key=lambda ch: ch.y, reverse=True)
            for i in range(len(chain)):
                ch = chain[i]
                members = clusters.get(ch.id, [])
                e_rx = len(members) * receive_energy(PACKET_SIZE)
                ch.energy -= e_rx
                if ch.energy <= 0:
                    ch.is_alive = False
                    continue

                if i < len(chain) - 1:
                    next_ch = chain[i + 1]
                    d = ch.distance(next_ch.x, next_ch.y)
                else:
                    d = ch.distance(*sink)
                e_tx = transmit_energy(PACKET_SIZE, d)
                ch.energy -= e_tx
                if ch.energy <= 0:
                    ch.is_alive = False

        chain_and_transmit(left_sector)
        chain_and_transmit(right_sector)

        if verbose and round % 100 == 0:
            print(f"[O3EACP-ADVANCE] Round {round}: {len(alive_nodes)} nodes alive")

    return energy_history, alive_history

def simulate_o3eacp_advance2(num_nodes=100, field_size=(100, 100), sink=(50, 200),
                              init_energy=0.25, P=0.05, max_rounds=1000, verbose=False):
    nodes = [Node(i,
                  np.random.uniform(0, field_size[0]),
                  np.random.uniform(0, field_size[1]),
                  init_energy) for i in range(num_nodes)]

    max_distance = np.sqrt(field_size[0]**2 + field_size[1]**2)
    alive_history = []
    energy_history = []

    for round in range(max_rounds):
        alive_nodes = [n for n in nodes if n.is_alive]
        if not alive_nodes:
            break
        alive_history.append(len(alive_nodes))
        total_energy = sum(n.energy for n in alive_nodes)
        energy_history.append(total_energy)

        # CH 選擇
        cluster_heads = []
        for node in alive_nodes:
            distance_factor = node.distance(*sink) / max_distance
            energy_factor = node.energy / init_energy
            score = energy_factor * distance_factor
            if np.random.rand() < score * P:
                cluster_heads.append(node)

        # 分配 cluster members
        clusters = {ch.id: [] for ch in cluster_heads}
        for node in alive_nodes:
            if node not in cluster_heads:
                closest_ch = min(cluster_heads, key=lambda ch: node.distance(ch.x, ch.y), default=None)
                if closest_ch:
                    clusters[closest_ch.id].append(node)
                    d = node.distance(closest_ch.x, closest_ch.y)
                    e_tx = transmit_energy(PACKET_SIZE, d)
                    node.energy -= e_tx
                    if node.energy <= 0:
                        node.is_alive = False

        # === 四象限區域劃分 ===
        def quadrant(ch):
            if ch.x <= sink[0] and ch.y >= sink[1]:
                return 0  # 左上
            elif ch.x > sink[0] and ch.y >= sink[1]:
                return 1  # 右上
            elif ch.x <= sink[0] and ch.y < sink[1]:
                return 2  # 左下
            else:
                return 3  # 右下

        quadrants = {0: [], 1: [], 2: [], 3: []}
        for ch in cluster_heads:
            q = quadrant(ch)
            quadrants[q].append(ch)

        # 每區域執行最短鏈傳輸
        def shortest_chain_and_transmit(chs):
            if not chs:
                return
            visited = set()
            current = min(chs, key=lambda ch: ch.distance(*sink))
            order = [current]
            visited.add(current.id)
            while len(visited) < len(chs):
                next_ch = min((c for c in chs if c.id not in visited),
                              key=lambda c: c.distance(current.x, current.y),
                              default=None)
                if not next_ch:
                    break
                order.append(next_ch)
                visited.add(next_ch.id)
                current = next_ch

            order = order[::-1]  # 最遠的先傳
            for i in range(len(order)):
                ch = order[i]
                members = clusters.get(ch.id, [])
                e_rx = len(members) * receive_energy(PACKET_SIZE)
                ch.energy -= e_rx
                if ch.energy <= 0:
                    ch.is_alive = False
                    continue

                if i < len(order) - 1:
                    d = ch.distance(order[i + 1].x, order[i + 1].y)
                else:
                    d = ch.distance(*sink)
                e_tx = transmit_energy(PACKET_SIZE, d)
                ch.energy -= e_tx
                if ch.energy <= 0:
                    ch.is_alive = False

        for q in range(4):
            shortest_chain_and_transmit(quadrants[q])

        if verbose and round % 100 == 0:
            print(f"[O3EACP-ADVANCE2] Round {round}: {len(alive_nodes)} nodes alive")

    return energy_history, alive_history


if __name__ == "__main__":
    rounds = 500
    field =(400, 200)
    sink_node=(100, 400)
    leach_energy, leach_hist = simulate_leach(sink =sink_node,field_size=field,max_rounds=rounds)
    pegasis_energy, pegasis_hist = simulate_pegasis(sink =sink_node,field_size=field,max_rounds=rounds)
    eeacp_energy, eeacp_hist = simulate_eeacp(sink =sink_node,field_size=field,max_rounds=rounds)
    o3eacp_energy, o3eacp_hist = simulate_o3eacp(sink =sink_node,field_size=field,max_rounds=rounds)
    o3eacp_adv_energy, o3eacp_adv_hist = simulate_o3eacp_advanced(sink=sink_node, field_size=field, max_rounds=rounds)
    o3eacp_adv2_energy, o3eacp_adv2_hist = simulate_o3eacp_advance2(sink=sink_node, field_size=field, max_rounds=rounds)

    plt.plot(leach_hist, label="LEACH")
    plt.plot(pegasis_hist, label="PEGASIS")
    plt.plot(eeacp_hist, label="EEACP")
    plt.plot(o3eacp_hist, label="O3EACP")
    plt.plot(o3eacp_adv_hist, label="O3EACP-ADVANCE")
    plt.plot(o3eacp_adv2_hist, label="O3EACP-ADV2")

    plt.xlabel("Round")
    plt.ylabel("Alive Nodes")
    plt.title("WSN Protocols Comparison")
    plt.grid(True)
    plt.legend()
    plt.savefig("Alive Nodes.png", dpi=300)
    plt.show()

    plt.plot(leach_energy, label="LEACH Energy")
    plt.plot(pegasis_energy, label="PEGASIS Energy")
    plt.plot(eeacp_energy, label="EEACP Energy")
    plt.plot(o3eacp_energy, label="O3EACP Energy")
    plt.plot(o3eacp_adv_energy, label="O3EACP-ADVANCE Energy")
    plt.plot(o3eacp_adv2_energy, label="O3EACP-ADV2 Energy")

    plt.xlabel("Round")
    plt.ylabel("Total Remaining Energy (Joules)")
    plt.title("WSN Protocols: Energy Consumption")
    plt.grid(True)
    plt.legend()
    plt.savefig("Energy Consumption.png", dpi=300)  # 儲存圖片到目前目錄

    plt.tight_layout()
    plt.show()
