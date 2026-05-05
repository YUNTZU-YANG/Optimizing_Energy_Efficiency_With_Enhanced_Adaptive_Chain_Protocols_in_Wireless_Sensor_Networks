import random
import math

class Model:
    def __init__(self, n, p, Eo):
        self.n = n
        self.x = 100
        self.y = 100
        self.sink_x = self.x * 2.0
        self.sink_y = 400
        self.sinkE = 1000
        self.p = p
        self.Eo = Eo
        self.Eelec = 50e-9
        self.ETX = 50e-9
        self.ER = 50e-9
        self.Efs = 10e-12
        self.Emp = 0.0013e-12
        self.EDA = 5e-9
        self.do = math.sqrt(self.Efs / self.Emp)
        self.rmax = 200
        self.data_packet_len = 2000
        self.hello_packet_len = 2000
        self.NumPacket = 10
        self.RR = 0.5 * self.x * math.sqrt(2)
        self.angle_threshold = 90  # O3EACP angle in degrees

class Sensor:
    def __init__(self):
        self.xd = self.yd = 0
        self.G = self.df = self.rs = 0
        self.type = 'N'
        self.Eo = self.E = 0.0
        self.id = self.MCH = 0
        self.dis2sink = self.dis2ch = self.RR = 0
        self.sector = None
        self.next_hop = -1

def create_sensors(self, my_model):
    sensors = [Sensor() for _ in range(my_model.n + 1)]
    sensors[my_model.n].xd = my_model.sink_x
    sensors[my_model.n].yd = my_model.sink_y
    sensors[my_model.n].E = my_model.sinkE
    sensors[my_model.n].id = my_model.n
    sensors[my_model.n].type = 'S'
    for i, sensor in enumerate(sensors[:-1]):
        sensor.xd = random.uniform(0, my_model.x)
        sensor.yd = random.uniform(0, my_model.y)
        sensor.Eo = my_model.Eo  # Fix: Set initial energy
        sensor.E = my_model.Eo     # Set current energy
        sensor.id = i
        sensor.RR = my_model.RR
        sensor.MCH = my_model.n
        sensor.dis2sink = math.sqrt(
            (sensor.xd - sensors[-1].xd)**2 + (sensor.yd - sensors[-1].yd)**2
        )
        sensor.sector = 'left' if sensor.xd < my_model.sink_x else 'right'
    return sensors

def reset(sensors: list[Sensor], my_model: Model, round_number):
    for sensor in sensors[:-1]:
        if round_number % round(1 / my_model.p) == 0:
            sensor.G = 0
        sensor.MCH = my_model.n
        if sensor.type != 'S':
            sensor.type = 'N'
        sensor.dis2ch = float('inf')
        sensor.next_hop = -1
    return 0, 0, 0, 0