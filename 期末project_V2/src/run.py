from src import init, election, find, join
import copy
import math

def zeros(row, column=1):
    return [[0] * column for _ in range(row)] if row > 1 else [0] * column

class Simulation:
    def __init__(self, n=100, p=0.05, No=0, Eo=0.25, state=2, protocol='O3E'):
        self.n = n
        self.p = p
        self.Eo = Eo
        self.No = No
        self.state = state
        self.protocol = protocol.upper()
        self.dead_num = []
        self.first_dead = -1
        self.initEnergy = 0
        self.alive = n
        self.my_model = init.Model(n, p, Eo)
        self.SRP = zeros(1, self.my_model.rmax + 1)
        self.RP = zeros(1, self.my_model.rmax + 1)
        self.SDP = zeros(1, self.my_model.rmax + 1)
        self.RDP = zeros(1, self.my_model.rmax + 1)
        self.srp = self.rrp = self.sdp = self.rdp = 0
        self.packets_to_bm = 0
        self.sum_dead_nodes = zeros(1, self.my_model.rmax + 1)
        self.ch_per_round = zeros(1, self.my_model.rmax + 1)
        self.alive_sensors = zeros(1, self.my_model.rmax + 1)
        self.alive_sensors[0] = n
        self.sum_energy_left_all_nodes = zeros(1, self.my_model.rmax + 1)
        self.avg_energy_all_sensor = zeros(1, self.my_model.rmax + 1)
        self.consumed_energy = zeros(1, self.my_model.rmax + 1)
        self.Enheraf = zeros(1, self.my_model.rmax + 1)

    def start(self):
        self.__create_sen()
        self.__start_simulation()
        return self.__main_loop()

    def __create_sen(self):
        self.Sensors = init.create_sensors(self.my_model)
        for sensor in self.Sensors[:-1]:
            self.initEnergy += sensor.E
        self.sum_energy_left_all_nodes[0] = self.initEnergy
        self.avg_energy_all_sensor[0] = self.initEnergy / self.n

    def __start_simulation(self):
        self.sender = [self.n]
        self.receivers = list(range(self.n))
        self.srp, self.rrp, self.sdp, self.rdp = find.start(
            self.Sensors, self.my_model, self.sender, self.receivers,
            self.srp, self.rrp, self.sdp, self.rdp, packet_type='Hello'
        )
        self.SRP[0] = self.srp
        self.RP[0] = self.rrp
        self.SDP[0] = self.sdp
        self.RDP[0] = self.rdp

    def build_chain(self, sector_nodes, angle_threshold):
        chain = []
        if not sector_nodes:
            return chain
        current_node = min(sector_nodes, key=lambda s: s.dis2sink)
        chain.append(current_node)
        remaining_nodes = [n for n in sector_nodes if n != current_node]
        while remaining_nodes:
            next_node = None
            min_dist = float('inf')
            for node in remaining_nodes:
                dist = math.sqrt((current_node.xd - node.xd)**2 + (current_node.yd - node.yd)**2)
                angle = math.atan2(node.yd - current_node.yd, node.xd - current_node.xd)
                if dist < min_dist and abs(math.degrees(angle)) <= angle_threshold:
                    min_dist = dist
                    next_node = node
            if next_node:
                chain.append(next_node)
                current_node.next_hop = next_node.id
                remaining_nodes.remove(next_node)
                current_node = next_node
            else:
                break
        return chain

    def __check_dead_num(self, round_number):
        for sensor in self.Sensors:
            if sensor.E <= 0 and sensor not in self.dead_num:
                sensor.df = 1
                self.dead_num.append(sensor)
                if not self.first_dead and len(self.dead_num) == 1:
                    self.first_dead = round_number

    def __leach_phase(self, round_number):
        # LEACH cluster head selection
        self.list_CH = election.start(self.Sensors, self.my_model, round_number, self.state, self.protocol)
        self.no_of_ch = len(self.list_CH)
        self.__broadcast_cluster_head()
        join.start(self.Sensors, self.my_model, self.list_CH)

        # LEACH steady-state phase
        for _ in range(self.my_model.NumPacket):
            for receiver in self.list_CH:
                sender = find.findSenders(self.Sensors, receiver)
                self.srp, self.rrp, self.sdp, self.rdp = find.start(
                    self.Sensors, self.my_model, sender, [receiver],
                    self.srp, self.rrp, self.sdp, self.rdp, packet_type='Data'
                )
        for sender in self.Sensors:
            if sender.MCH == self.n and sender.id != self.n and sender.E > 0:
                self.srp, self.rrp, self.sdp, self.rdp = find.start(
                    self.Sensors, self.my_model, [sender.id], [self.n],
                    self.srp, self.rrp, self.sdp, self.rdp, packet_type='Data'
                )
        for sender in self.list_CH:
            self.srp, self.rrp, self.sdp, self.rdp = find.start(
                self.Sensors, self.my_model, [sender], [self.n],
                self.srp, self.rrp, self.sdp, self.rdp, packet_type='Data'
            )

    def __o3eacp_phase(self, round_number):
        # Sector division
        left_sector = [s for s in self.Sensors[:-1] if s.sector == 'left' and s.E > 0]
        right_sector = [s for s in self.Sensors[:-1] if s.sector == 'right' and s.E > 0]

        # Cluster head selection
        self.list_CH = election.start(self.Sensors, self.my_model, round_number, self.state, self.protocol)
        self.no_of_ch = len(self.list_CH)
        self.__broadcast_cluster_head()
        join.start(self.Sensors, self.my_model, self.list_CH)

        # Chain formation and transmission
        for sector_nodes in [left_sector, right_sector]:
            chain = self.build_chain(sector_nodes, self.my_model.angle_threshold)
            for i in range(len(chain)-1):
                sender = chain[i]
                receiver = chain[i+1]
                self.srp, self.rrp, self.sdp, self.rdp = find.start(
                    self.Sensors, self.my_model, [sender.id], [receiver.id],
                    self.srp, self.rrp, self.sdp, self.rdp, packet_type='Data'
                )
            if chain:
                last_node = chain[-1]
                self.srp, self.rrp, self.sdp, self.rdp = find.start(
                    self.Sensors, self.my_model, [last_node.id], [self.n],
                    self.srp, self.rrp, self.sdp, self.rdp, packet_type='Data'
                )

    def __broadcast_cluster_head(self):
        for ch_id in self.list_CH:
            self.receivers = find.findReceivers(self.Sensors, self.my_model, ch_id, self.Sensors[ch_id].RR)
            self.srp, self.rrp, self.sdp, self.rdp = find.start(
                self.Sensors, self.my_model, [ch_id], self.receivers,
                self.srp, self.rrp, self.sdp, self.rdp, packet_type='Hello'
            )

    def __statistics(self, round_number):
        self.sum_dead_nodes[0][round_number] = len(self.dead_num)
        self.ch_per_round[0][round_number] = self.no_of_ch
        self.SRP[0][round_number] = self.srp
        self.RP[0][round_number] = self.rrp
        self.SDP[0][round_number] = self.sdp
        self.RDP[0][round_number] = self.rdp
        self.alive = sum(1 for sensor in self.Sensors[:-1] if sensor.E > 0)
        sum_energy_left = sum(sensor.E for sensor in self.Sensors[:-1] if sensor.E > 0)
        self.alive_sensors[0][round_number] = self.alive
        self.sum_energy_left_all_nodes[0][round_number] = sum_energy_left
        self.avg_energy_all_sensor[0][round_number] = sum_energy_left / self.alive if self.alive else 0
        self.consumed_energy[0][round_number] = (self.initEnergy - sum_energy_left) / self.n
        En = sum(pow(sensor.E - self.avg_energy_all_sensor[0][round_number], 2) for sensor in self.Sensors if sensor.E > 0)
        self.Enheraf[0][round_number] = En / self.alive if self.alive else 0

        # Terminal output for each round
        print(f"Round {round_number}: Alive={self.alive}, CHs={self.no_of_ch}, "
              f"EnergyLeft={sum_energy_left:.6f}J, AvgConsumed={self.consumed_energy[0][round_number]:.6f}J")

    def __main_loop(self):
        results = {'noeuds': None, 'model': None, 'rounds': 0, 'alive_sensors': self.alive_sensors[0],
                   'energy_left': self.sum_energy_left_all_nodes[0], 'first_dead': self.first_dead}
        for round_number in range(1, self.my_model.rmax + 1):
            self.srp, self.rrp, self.sdp, self.rdp = init.reset(self.Sensors, self.my_model, round_number)
            if self.protocol == 'LEACH':
                self.__leach_phase(round_number)
            elif self.protocol == 'O3E':
                self.__o3eacp_phase(round_number)
            self.__check_dead_num(round_number)
            self.__statistics(round_number)
            if round_number == self.No:
                results['noeuds'] = copy.deepcopy(self.Sensors)
                results['model'] = copy.deepcopy(self.my_model)
            if len(self.dead_num) >= self.n:
                results['rounds'] = round_number
                break
        if not results['rounds']:
            results['rounds'] = self.my_model.rmax
        return results