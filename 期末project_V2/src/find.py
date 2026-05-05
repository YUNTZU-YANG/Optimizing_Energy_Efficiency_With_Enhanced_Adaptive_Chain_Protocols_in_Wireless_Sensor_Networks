from src.init import *
import math

def zeros(row, column=1):
    return [[0] * column for _ in range(row)] if row > 1 else [0] * column

def findReceivers(sensors: list[Sensor], my_model: Model, sender, sender_rr, protocol='LEACH'):
    receiver = []
    distance = zeros(1, my_model.n)
    for i, sensor in enumerate(sensors[:-1]):
        distance[0][i] = math.sqrt(
            (sensor.xd - sensors[sender].xd)**2 + (sensor.yd - sensors[sender].yd)**2
        )
        if protocol == 'O3E':
            angle = math.degrees(math.atan2(sensor.yd - sensors[sender].yd, sensor.xd - sensors[sender].xd))
            if distance[0][i] <= sender_rr and sender != sensor.id and abs(angle) <= my_model.angle_threshold:
                receiver.append(sensor.id)
        else:
            if distance[0][i] <= sender_rr and sender != sensor.id:
                receiver.append(sensor.id)
    return receiver

def findSenders(sensors: list[Sensor], receiver, protocol='LEACH'):
    sender = []
    for sensor in sensors[:-1]:
        if protocol == 'O3E' and sensor.next_hop == receiver and sensor.id != receiver:
            sender.append(sensor.id)
        elif protocol == 'LEACH' and sensor.MCH == receiver and sensor.id != receiver:
            sender.append(sensor.id)
    return sender

def send_rec(sensors: list[Sensor], sender, sap):
    if sensors[sender].E > 0:
        sap += 1
    else:
        sensors[sender].df = 1
    return sap

def start(sensors: list[Sensor], my_model: Model, senders: list, receivers: list, srp, rrp, sdp, rdp, packet_type: str, protocol='LEACH'):
    sent_packets = rec_packets = 0
    PacketSize = my_model.hello_packet_len if packet_type == 'Hello' else my_model.data_packet_len
    for sender in senders:
        for receiver in receivers:
            distance = math.sqrt(
                (sensors[sender].xd - sensors[receiver].xd)**2 +
                (sensors[sender].yd - sensors[receiver].yd)**2
            )
            if distance > my_model.do:
                sensors[sender].E -= my_model.ETX * PacketSize + my_model.Emp * PacketSize * distance**4
                sent_packets = send_rec(sensors, sender, sent_packets)
            else:
                sensors[sender].E -= my_model.ETX * PacketSize + my_model.Efs * PacketSize * distance**2
                sent_packets = send_rec(sensors, sender, sent_packets)
    for receiver in receivers:
        sensors[receiver].E -= (my_model.ERX + my_model.EDA) * PacketSize
    for sender in senders:
        for receiver in receivers:
            if sensors[receiver].E > 0 and sensors[sender].E > 0:
                rec_packets += 1
            elif sensors[receiver].E < 0:
                sensors[receiver].df = 1
    if packet_type == 'Hello':
        srp += sent_packets
        rrp += rec_packets
    else:
        sdp += sent_packets
        rdp += rec_packets
    return srp, rrp, sdp, rdp