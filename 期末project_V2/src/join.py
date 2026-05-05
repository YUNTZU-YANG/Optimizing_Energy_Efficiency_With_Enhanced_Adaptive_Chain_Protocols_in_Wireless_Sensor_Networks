from src.init import *
import math

def zeros(row, column):
    return [[0] * column for _ in range(row)]

def get_min_and_id_of_chain_node(myModel: Model, chain_nodes, distance: list):
    min_dist_from_all_nodes = []
    id_of_min_dist_node = []
    for node in range(myModel.n):
        min_dist = float('inf')
        node_id = -1
        for ch in range(len(chain_nodes)):
            if distance[ch][node] <= min_dist:
                min_dist = distance[ch][node]
                node_id = ch
        min_dist_from_all_nodes.append(min_dist)
        id_of_min_dist_node.append(node_id)
    return min_dist_from_all_nodes, id_of_min_dist_node

def start(Sensors: list[Sensor], myModel: Model, TotalCH, protocol='LEACH'):
    number_of_ch = len(TotalCH)
    if number_of_ch > 0:
        distance = zeros(number_of_ch, myModel.n)
        for i in range(myModel.n):
            for j in range(number_of_ch):
                distance[j][i] = math.sqrt(
                    (Sensors[i].xd - Sensors[TotalCH[j]].xd)**2 +
                    (Sensors[i].yd - Sensors[TotalCH[j]].yd)**2
                )
        min_dist_from_all_ch, id_of_min_dist_ch = get_min_and_id_of_chain_node(myModel, TotalCH, distance)
        for i, sensor in enumerate(Sensors[:-1]):
            if sensor.E > 0:
                if protocol == 'O3E' and Sensors[TotalCH[id_of_min_dist_ch[i]]].sector == sensor.sector:
                    condition = min_dist_from_all_ch[i] <= myModel.RR and min_dist_from_all_ch[i] < sensor.dis2sink
                else:
                    condition = min_dist_from_all_ch[i] <= myModel.RR
                if condition:
                    sensor.MCH = TotalCH[id_of_min_dist_ch[i]]
                    sensor.dis2ch = min_dist_from_all_ch[i]
                else:
                    sensor.MCH = myModel.n
                    sensor.dis2ch = sensor.dis2sink